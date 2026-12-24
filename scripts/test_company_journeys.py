"""Self-service company onboarding and real browser company boundaries."""
from datetime import datetime, timedelta
from pathlib import Path
import re
import uuid
from zoneinfo import ZoneInfo
from io import BytesIO
from pypdf import PdfReader
from playwright.sync_api import expect, sync_playwright
from test_subscription_journeys import API, WEB, api, login

ROOT = Path(__file__).resolve().parents[1]


def company_form(page, name, slug, email):
    page.goto(f"{WEB}/company/register")
    page.locator("#company-name").fill(name)
    page.locator("#company-slug").fill(slug)
    page.locator("#admin-name").fill("Workspace owner")
    page.locator("#admin-email").fill(email)
    page.locator("#admin-password").fill("Owner@Secure123")
    page.locator("#admin-confirm").fill("Owner@Secure123")


def workspace_login(page, slug, email, password, landing):
    page.goto(f"{WEB}/login?workspace={slug}")
    page.locator("#email").fill(email); page.locator("#password").fill(password)
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.wait_for_url(f"**{landing}")


def run():
    token = uuid.uuid4().hex[:8]
    slug_a, slug_b = f"company-a-{token}", f"company-b-{token}"
    name_a, name_b = f"Acme Services {token}", f"Beacon Services {token}"
    email = f"owner_{token}@companies.test"
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    output = ROOT / "test-results/company-browser"
    output.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        a, b = browser.new_context(), browser.new_context()
        admin, other = a.new_page(), b.new_page()
        admin.goto(WEB)
        expect(admin.get_by_role("link", name="Create your company", exact=True)).to_be_visible()
        admin.screenshot(path=str(output / "home-desktop.png"), full_page=True)
        admin.set_viewport_size({"width":390,"height":844})
        assert admin.evaluate("document.documentElement.scrollWidth <= innerWidth")
        admin.screenshot(path=str(output / "home-mobile.png"), full_page=True)
        admin.set_viewport_size({"width":1440,"height":1000})
        company_form(admin, name_a, slug_a, email)
        admin.get_by_role("button", name="Create company", exact=True).click()
        admin.wait_for_url("**/app", timeout=30000)
        expect(admin.get_by_role("link", name=name_a, exact=True)).to_be_visible()
        company_form(other, name_b, slug_a, email)
        other.get_by_role("button", name="Create company", exact=True).click()
        expect(other.get_by_role("alert").filter(has_text="already taken")).to_be_visible()
        assert other.locator("#admin-email").input_value() == email
        other.locator("#company-slug").fill(slug_b)
        other.get_by_role("button", name="Create company", exact=True).click()
        other.wait_for_url("**/app", timeout=30000)
        assert a.request.get(f"{API}/auth/me").json()["workspace"]["slug"] == slug_a
        assert b.request.get(f"{API}/auth/me").json()["workspace"]["slug"] == slug_b
        print("PASS: Public home and independent companies; duplicate slug feedback preserves input; same administrator email is scoped")
        admin.goto(f"{WEB}/app/company")
        admin.get_by_label("Tax / GST number", exact=True).fill("ACME-GST")
        admin.get_by_label("Billing email", exact=True).fill(f"billing_{token}@companies.test")
        admin.get_by_role("button", name="Save company settings", exact=True).click()
        expect(admin.get_by_text("Company settings saved.", exact=True)).to_be_visible()
        admin.set_viewport_size({"width":390,"height":844})
        assert admin.evaluate("document.documentElement.scrollWidth <= innerWidth")
        admin.screenshot(path=str(output / "company-mobile.png"),full_page=True)
        admin.set_viewport_size({"width":1440,"height":1000})
        plan=api(a,"/plans",{"name":f"Acme monthly {token}","base_fee":"100.00","minimum_seats":1,"extra_seat_unit_price":"0.00","interval":"MONTHLY"})
        assert b.request.get(f"{API}/plans/{plan['id']}").status==404
        assert b.request.get(f"{API}/plans").json()["total"]==0
        admin.goto(f"{WEB}/app/staff")
        admin.get_by_role("button",name="Provision Staff",exact=True).click()
        modal=admin.get_by_role("dialog")
        staff_email=f"staff_{token}@companies.test"
        modal.get_by_placeholder("Staff member full name",exact=True).fill("Acme operator")
        modal.get_by_placeholder("staff@brightloop.test",exact=True).fill(staff_email)
        modal.locator('input[type="password"]').nth(0).fill("Staff@Secure123")
        modal.locator('input[type="password"]').nth(1).fill("Staff@Secure123")
        modal.get_by_role("button",name="Provision Staff",exact=True).click()
        expect(modal).not_to_be_visible()
        staff_context=browser.new_context(); staff=staff_context.new_page()
        staff.on("dialog", lambda dialog: dialog.accept())
        workspace_login(staff,slug_a,staff_email,"Staff@Secure123","/app")
        assert staff_context.request.get(f"{API}/workspaces/current").status==403
        customer_context=browser.new_context(); customer=customer_context.new_page()
        customer_email=f"customer_{token}@companies.test"
        customer.goto(f"{WEB}/register?workspace={slug_a}")
        customer.locator("#name").fill("Acme customer")
        customer.locator("#email").fill(customer_email)
        customer.locator("#password").fill("Customer@Secure123")
        customer.locator("#confirmPassword").fill("Customer@Secure123")
        customer.get_by_role("button",name="Sign up",exact=True).click()
        customer.wait_for_url("**/login?*")
        workspace_login(customer,slug_a,customer_email,"Customer@Secure123","/portal")
        customer_id=customer_context.request.get(f"{API}/auth/me").json()["customer_id"]
        staff.goto(f"{WEB}/app/subscriptions/new")
        staff.get_by_role("combobox",name=re.compile(r"^Customer")).select_option(customer_id)
        staff.get_by_role("combobox",name=re.compile(r"^Plan")).select_option(plan["id"])
        staff.get_by_label("Service expiry (exclusive)",exact=True).fill((today+timedelta(days=90)).isoformat())
        staff.get_by_role("button",name="Save draft",exact=True).click()
        staff.wait_for_url(re.compile(r"/app/subscriptions/[0-9a-f-]+$"))
        sub_id=staff.url.rsplit("/",1)[1]
        for button in ("Issue quotation","Confirm agreement","Activate service"):
            with staff.expect_response(lambda response: response.request.method == "POST" and response.url.endswith("/commands")) as operation:
                staff.get_by_role("button",name=button,exact=True).click()
            assert operation.value.ok, f"{button}: {operation.value.status} {operation.value.text()}"

        expect(staff.get_by_text(re.compile("ACTIVE · 1 seats"))).to_be_visible()
        api(a,"/billing-runs",{"as_of_date":today.isoformat(),"subscription_id":sub_id})
        invoice=a.request.get(f"{API}/invoices?subscription_id={sub_id}").json()["items"][0]
        assert b.request.get(f"{API}/invoices/{invoice['id']}/document").status==404
        pdf=a.request.get(f"{API}/invoices/{invoice['id']}/document")
        assert pdf.ok and pdf.headers.get("content-type", "").startswith("application/pdf")
        text="\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf.body())).pages)
        assert name_a in text and "ACME-GST" in text and name_b not in text
        print("PASS: Company admin provisions staff; company customer signs up; staff creates and activates the customer's subscription; invoice uses its own issuer")
        admin.goto(f"{WEB}/app/products")
        expect(admin.get_by_placeholder(re.compile("Search"))).to_be_visible()
        admin.wait_for_load_state("networkidle")
        tab=a.new_page(); workspace_login(tab,slug_b,email,"Owner@Secure123","/app")
        with admin.expect_response(lambda response: response.url.startswith(f"{API}/products?")) as denied:
            admin.get_by_placeholder(re.compile("Search")).fill("changed-company")
        assert denied.value.status==401
        assert denied.value.request.headers.get("x-workspace-slug")==slug_a
        print("PASS: An old tab retains its company scope and cannot read/write the newly selected company's data")
        browser.close()


if __name__ == "__main__":
    run()
