"""Exercise real discount history, cap editing and scheduled cutoff badges."""
from datetime import datetime, timedelta
import re
import uuid
from pathlib import Path
from zoneinfo import ZoneInfo
from playwright.sync_api import expect, sync_playwright
from test_subscription_journeys import API, WEB, api, login


def run():
    suffix = uuid.uuid4().hex[:8]
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    name = f"Audit management {suffix}"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context()
        page = context.new_page()
        login(page, "admin_bootstrap@brightloop.test", "Admin@Secure123", "/app")
        customer = api(context, "/customers", {"name": name, "email": f"manage_{suffix}@brightloop.test"})
        plan = api(context, "/plans", {"name": name, "base_fee": "100.00", "minimum_seats": 1,
                                       "extra_seat_unit_price": "0.00", "interval": "DAILY"})
        rule = api(context, "/discounts", {"name": name, "maximum_uses": 20, "initial_revision": {
            "type": "PERCENT", "rate": "10.00", "scope": "SUBSCRIPTION", "valid_from": (today-timedelta(days=20)).isoformat(),
            "valid_to": (today + timedelta(days=30)).isoformat(), "product_ids": []}})
        sub = api(context, "/subscriptions?issue=true", {"customer_id": customer["id"], "plan_id": plan["id"],
            "seat_quantity": 1, "start_date": (today-timedelta(days=11)).isoformat(), "expiry_date": (today + timedelta(days=10)).isoformat(),
            "lines": [], "discount_id": rule["id"]})
        for action in ("CONFIRM", "ACTIVATE"):
            sub = api(context, f"/subscriptions/{sub['id']}/commands", {"action": action,
                "expected_version": sub["version"], "request_key": uuid.uuid4().hex})
        api(context, "/billing-runs", {"subscription_id": sub["id"], "as_of_date": today.isoformat()})
        history = context.request.get(f"{API}/discounts/{rule['id']}/redemptions").json()
        assert history["total"] == 12
        page.goto(f"{WEB}/app/discounts")
        page.get_by_placeholder(re.compile("Search")).fill(name)
        row = page.get_by_role("row").filter(has_text=name)
        row.get_by_role("button", name="Manage", exact=True).click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_role("link", name=history["items"][0]["invoice_number"], exact=True)).to_be_visible()
        page.add_script_tag(path=str(Path(__file__).resolve().parents[1] / "frontend/node_modules/axe-core/axe.min.js"))
        violations = page.evaluate("""async () => (await axe.run(document.querySelector('dialog'),
            {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa']}})).violations""")
        assert not violations, [(v['id'], len(v['nodes'])) for v in violations]
        page.route(f"**/discounts/{rule['id']}/redemptions?page=2*", lambda route: route.fulfill(
            status=503, content_type="application/json", body='{"error":{"code":"TEMPORARY","message":"Temporary history failure"}}'), times=1)
        dialog.get_by_role("button", name="Next", exact=True).click()
        expect(dialog.get_by_role("alert")).to_contain_text("Temporary history failure")
        expect(dialog.get_by_role("link", name=history["items"][0]["invoice_number"], exact=True)).not_to_be_visible()
        dialog.get_by_role("button", name="Retry history", exact=True).click()
        expect(dialog.get_by_role("link", name=history["items"][10]["invoice_number"], exact=True)).to_be_visible()
        dialog.get_by_label("Usage cap", exact=True).fill("25")
        dialog.get_by_role("button", name="Save rule", exact=True).click()
        expect(dialog).not_to_be_visible()
        expect(row.get_by_text("12 / 25", exact=True)).to_be_visible()
        api(context, f"/discounts/{rule['id']}/deactivate", {"disabled_from": (today+timedelta(days=2)).isoformat()})
        page.reload()
        expect(page.get_by_text(f"Active until {today+timedelta(days=2)}", exact=True)).to_be_visible()
        browser.close()
    print("Discount management: real invoice history, saved cap and future cutoff display PASS")


if __name__ == "__main__":
    run()
