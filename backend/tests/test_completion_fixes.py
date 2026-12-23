from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
import uuid

from test_subscriptions import draft_data, headers
from test_billing import contract
from app.core.datetime_utils import get_business_today
from app.models.catalog import Plan
from app.models.discounts import DiscountRule, DiscountRevision, DiscountRedemption
from app.schemas.subscriptions import LifecycleIntent, SubscriptionDraft
from app.services.billing import process_next_period
from app.services.calendar import boundary
from app.services.lifecycle import schedule_intent, apply_event
from app.services.reporting import dashboard
from sqlalchemy import select, func


def test_history_returns_committed_redemption(db, client, admin_auth, draft_data):
    today = get_business_today()
    rule = DiscountRule(name="Audit probe", maximum_uses=10)
    db.add(rule); db.flush()
    db.add(DiscountRevision(rule_id=rule.id, revision=1, type="PERCENT", scope="SUBSCRIPTION",
                           rate=Decimal("10"), valid_from=today-timedelta(days=1), valid_to=today+timedelta(days=365)))
    db.commit()
    sub = contract(db, admin_auth["user"], draft_data, start_date=today.isoformat(),
                   expiry_date=(today+timedelta(days=365)).isoformat(), discount_id=rule.id)
    process_next_period(db, sub.id, today); db.commit()
    assert db.scalar(select(func.count()).select_from(DiscountRedemption).where(DiscountRedemption.rule_id==rule.id)) == 1
    response = client.get(f"/api/v1/discounts/{rule.id}/redemptions", headers=headers(admin_auth))
    assert response.status_code == 200
    assert response.json()["total"] == 1 and len(response.json()["items"]) == 1
    process_next_period(db, sub.id, boundary(today, "MONTHLY", 1)); db.commit()
    url = f"/api/v1/discounts/{rule.id}"
    data = {"name": "Edited audit rule", "maximum_uses": 1, "expected_version": rule.version}
    assert client.patch(url, headers=headers(admin_auth), json=data).status_code == 422
    data["maximum_uses"] = 3
    assert client.patch(url, headers=headers(admin_auth), json=data).status_code == 200
    assert client.patch(url, headers=headers(admin_auth), json=data).status_code == 409
    current = client.get(url, headers=headers(admin_auth)).json()
    renamed = client.patch(url, headers=headers(admin_auth), json={"name": "Renamed only", "expected_version": current["version"]})
    assert renamed.status_code == 200 and renamed.json()["maximum_uses"] == 3


def test_renewed_term_does_not_display_old_expiry(db, admin_auth, draft_data):
    today = get_business_today()
    sub = contract(db, admin_auth["user"], draft_data,
                   start_date=(today-timedelta(days=30)).isoformat(), expiry_date=today.isoformat())
    proposal = SubscriptionDraft(**{**draft_data,"start_date":today.isoformat(),
                                   "expiry_date":(today+timedelta(days=365)).isoformat()})
    event = schedule_intent(db, sub, LifecycleIntent(action="RENEW", effective_date=today,
                            reason="Audit renewal", proposal=proposal), admin_auth["user"])
    apply_event(db, sub, event, as_of=today); db.commit()
    cards = [row for row in dashboard(db, admin_auth["user"])["ending_subscriptions"] if row["id"]==sub.id]
    assert cards == []


def test_existing_term_addon_survives_closed_sales_window(db, client, admin_auth, draft_data):
    today = get_business_today()
    sub = contract(db, admin_auth["user"], draft_data, start_date=today.isoformat(),
                   expiry_date=(today+timedelta(days=365)).isoformat())
    plan = db.get(Plan, sub.plan_id); plan.available_to=today; db.commit()
    effective = boundary(today, "MONTHLY", 1)
    response = client.post(f"/api/v1/subscriptions/{sub.id}/lifecycle", headers=headers(admin_auth), json={
        "action":"ADDON_CHANGE", "effective_date":effective.isoformat(), "reason":"Audit additional seats",
        "expected_version":sub.version, "request_key":uuid.uuid4().hex,
        "proposal":{**draft_data, "start_date":effective.isoformat(), "seat_quantity":8, "lines":[]}})
    assert response.status_code == 200, response.text


def test_email_escapes_names_and_uses_primary_origin():
    from app.services import email
    with patch.object(email, "get_settings", return_value=SimpleNamespace(
            FRONTEND_ORIGIN="http://localhost:3000,http://127.0.0.1:3000")), \
            patch.object(email, "send_email", return_value=True) as sender:
        for method in (email.send_password_reset_email, email.send_customer_verification_email):
            method("probe@brightloop.test", "<b>Audit probe</b>", "synthetic-token-not-a-secret")
            html = sender.call_args.args[3]
            assert "&lt;b&gt;Audit probe&lt;/b&gt;" in html and "<b>Audit probe</b>" not in html
            assert 'href="http://localhost:3000/' in html and ',http://127.0.0.1' not in html


def test_new_catalog_tax_assignment_rejects_inactive_but_retains_existing(db, client, admin_auth):
    from app.models.taxes import TaxRule
    tax = TaxRule(name="Retained audit tax", classification="VAT", rate=Decimal("5"))
    db.add(tax); db.commit()
    body = {"name": "Audit associated product", "type": "SERVICE", "sales_price": "10.00",
            "cost_price": "1.00", "tax_rule_ids": [str(tax.id)]}
    response = client.post("/api/v1/products", headers=headers(admin_auth), json=body)
    assert response.status_code == 201
    product_id = response.json()["id"]
    tax.active = False; db.commit()
    retained = client.patch(f"/api/v1/products/{product_id}", headers=headers(admin_auth),
                           json={"tax_rule_ids": [str(tax.id)]})
    assert retained.status_code == 200, retained.text
    body["name"] = "New invalid assignment"
    assert client.post("/api/v1/products", headers=headers(admin_auth), json=body).status_code == 422
