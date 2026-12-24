"""Real API isolation against disposable PostgreSQL company schemas."""
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
import ast
import os
import subprocess
import sys
import uuid
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings
from app.core.datetime_utils import get_business_today
from app.db.session import get_db
from app.main import app
from app.models.workspaces import Workspace
from app.schemas.workspaces import WorkspaceSignup
from app.services.workspaces import provision_workspace

PASSWORD = "Owner@Secure123"


@pytest.fixture
def platform():
    url = make_url(get_settings().TEST_DATABASE_URL)
    assert url.database == "brightloop_test" and url.host in {"127.0.0.1", "localhost"} and not url.query
    engine = create_engine(url)
    schema = "bl_platformtest_" + uuid.uuid4().hex
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        connection.execute(text("SELECT set_config('search_path', :schema, true)"), {"schema": schema})
        cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        cfg.attributes.update(connection=connection, quiet_embedded=True)
        command.upgrade(cfg, "head")
    factory = sessionmaker(bind=engine, info={"tenant_schema": schema})
    def root_db():
        with factory() as db:
            yield db
    previous = app.dependency_overrides.copy()
    app.dependency_overrides.clear()
    app.dependency_overrides[get_db] = root_db
    try:
        with ExitStack() as stack:
            yield {"client": lambda: stack.enter_context(TestClient(app)), "factory": factory, "engine": engine}
    finally:
        app.dependency_overrides.clear(); app.dependency_overrides.update(previous)
        with factory() as db:
            tenants = list(db.scalars(select(Workspace.schema_name).where(Workspace.slug != "brightloop")))
        with engine.begin() as connection:
            for tenant in tenants:
                assert tenant.startswith("bl_company_") and len(tenant) == 43
                connection.execute(text(f'DROP SCHEMA "{tenant}" CASCADE'))
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()


def post(client, slug, path, payload, method="POST"):
    csrf = client.get("/api/v1/auth/csrf", headers={"X-Workspace-Slug": slug})
    assert csrf.status_code == 200, csrf.text
    return client.request(method, "/api/v1" + path, json=payload,
        headers={"X-Workspace-Slug": slug, "X-CSRF-Token": csrf.json()["csrf_token"], "Origin": "http://localhost:3000"})


def signup(client, slug, email="owner@companies.test"):
    result = post(client, "brightloop", "/workspaces", {"company_name": f"Company {slug}", "slug": slug,
        "admin_name": "Company owner", "email": email, "password": PASSWORD})
    assert result.status_code == 201, result.text
    return result.json()


def login(client, slug, email="owner@companies.test", password=PASSWORD):
    result = post(client, slug, "/auth/login", {"email": email, "password": password})
    assert result.status_code == 200, result.text
    return result


def get(client, slug, path):
    return client.get("/api/v1" + path, headers={"X-Workspace-Slug": slug})


def test_same_email_company_accounts_and_foreign_catalog_customer_ids(platform):
    a, b = platform["client"](), platform["client"]()
    signup(a, "alpha"); signup(b, "bravo")
    assert login(a, "alpha").json()["user"]["workspace"]["slug"] == "alpha"
    assert login(b, "bravo").json()["user"]["workspace"]["slug"] == "bravo"
    product = post(a, "alpha", "/products", {"name": "Private product", "type": "SERVICE", "sales_price": "10.00", "cost_price": "2.00"})
    assert product.status_code == 201
    customer = post(a, "alpha", "/customers", {"name": "Alpha customer", "email": "client@companies.test"}).json()
    plan = post(a, "alpha", "/plans", {"name": "Private plan", "base_fee": "100.00", "minimum_seats": 1,
        "extra_seat_unit_price": "0.00", "interval": "MONTHLY"}).json()
    assert get(b, "bravo", "/products").json()["total"] == 0
    for path in [f"/products/{product.json()['id']}", f"/customers/{customer['id']}", f"/plans/{plan['id']}"]:
        assert get(b, "bravo", path).status_code == 404
    forged = post(b, "bravo", "/subscriptions", {"customer_id": customer["id"], "plan_id": plan["id"],
        "seat_quantity": 1, "start_date": get_business_today().isoformat(),
        "expiry_date": (get_business_today()+timedelta(days=90)).isoformat(), "lines": []})
    assert forged.status_code == 422 and forged.json()["error"]["message"] == "Referenced record does not exist or cannot be modified."
    assert get(b, "bravo", "/subscriptions").json()["total"] == 0
    token = a.cookies.get("brightloop_session")
    stranger = platform["client"]()
    assert stranger.get("/api/v1/products", headers={"X-Workspace-Slug": "bravo", "Authorization": f"Bearer {token}"}).status_code == 401
    assert get(a, "alpha", "/products").json()["total"] == 1


def test_company_billing_settings_snapshot_documents_payments_and_staff_roles(platform):
    a, b = platform["client"](), platform["client"]()
    signup(a,"alpha"); signup(b,"bravo"); login(a,"alpha"); login(b,"bravo")
    settings = get(a, "alpha", "/workspaces/current").json()
    changed = post(a,"alpha","/workspaces/current", {"name": "Alpha Issuer", "issuer": {"email":"billing@alpha.test", "tax_id":"ALPHA-GST"}, "expected_version":settings["version"]}, "PATCH")
    assert changed.status_code == 200
    assert get(b,"bravo","/workspaces/current").json()["name"] == "Company bravo"
    customer = post(a,"alpha","/customers",{"name":"Financial customer","email":"finance@companies.test"}).json()
    plan = post(a,"alpha","/plans",{"name":"Monthly","base_fee":"100.00","minimum_seats":1,"extra_seat_unit_price":"0.00","interval":"MONTHLY"}).json()
    today = get_business_today()
    sub = post(a,"alpha","/subscriptions?issue=true",{"customer_id":customer["id"],"plan_id":plan["id"],"seat_quantity":1,
        "start_date":today.isoformat(),"expiry_date":(today+timedelta(days=90)).isoformat(),"lines":[]}).json()
    for action in ("CONFIRM","ACTIVATE"):
        result = post(a,"alpha",f"/subscriptions/{sub['id']}/commands",{"action":action,"expected_version":sub["version"],"request_key":uuid.uuid4().hex})
        assert result.status_code == 200, result.text
        sub=result.json()
    run=post(a,"alpha","/billing-runs",{"as_of_date":today.isoformat(),"subscription_id":sub["id"]})
    assert run.status_code == 201, run.text
    invoice=get(a,"alpha",f"/invoices?subscription_id={sub['id']}").json()["items"][0]
    assert get(b,"bravo",f"/invoices/{invoice['id']}").status_code == 404
    assert get(a,"alpha",f"/invoices/{invoice['id']}/document").status_code == 200
    assert get(b,"bravo",f"/invoices/{invoice['id']}/document").status_code == 404
    confirmed=post(a,"alpha",f"/invoices/{invoice['id']}/commands",{"action":"CONFIRM","expected_version":invoice["version"],"request_key":uuid.uuid4().hex})
    assert confirmed.status_code == 200, confirmed.text
    payment=post(a,"alpha",f"/invoices/{invoice['id']}/payments",{"amount":"100.00","method":"CASH","payment_date":today.isoformat(),"note":"Full settlement","request_key":uuid.uuid4().hex})
    assert payment.status_code == 201, payment.text
    assert get(b,"bravo",f"/payments/{payment.json()['payment']['id']}/receipt").status_code == 404
    assert get(b,"bravo","/reports/summary").json()["received"] == "0.00"
    assert get(a,"alpha","/reports/summary").json()["received"] == "100.00"
    settings=get(a,"alpha","/workspaces/current").json()
    assert post(a,"alpha","/workspaces/current",{"name":"Renamed Alpha","issuer":settings["issuer"],"expected_version":settings["version"]},"PATCH").status_code == 200
    detail=get(a,"alpha",f"/invoices/{invoice['id']}").json()
    assert "Alpha Issuer" in str(detail) and "Renamed Alpha" not in str(detail)
    from app.services.workspaces import scoped_factory, workspace_info
    from app.services.scheduler import scheduler_tick, mark_worker_stopped
    with platform["factory"]() as db:
        factory = scoped_factory(db.get_bind(), workspace_info(db.scalar(select(Workspace).where(Workspace.slug=="alpha"))))
    from sqlalchemy.exc import DBAPIError
    with pytest.raises(DBAPIError):
        with factory() as protected:
            protected.execute(text("UPDATE payments SET amount = amount + 1 WHERE id = :id"), {"id": payment.json()["payment"]["id"]})
            protected.commit()
    with factory() as scoped:
        cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        cfg.attributes.update(connection=scoped.connection(), tenant_only=True, quiet_embedded=True)
        command.check(cfg)
    tick = scheduler_tick(session_factory=factory, lock_engine=platform["engine"], subscription_id=uuid.UUID(sub["id"]))
    mark_worker_stopped(tick["last_run_id"], session_factory=factory, lock_engine=platform["engine"])
    assert get(a,"alpha",f"/invoices?subscription_id={sub['id']}").json()["total"] == 1
    assert get(b,"bravo","/invoices").json()["total"] == 0
    assert get(a,"alpha","/billing-runs").json()["scheduler"]["state"] == "STOPPED"
    staff=post(a,"alpha","/staff",{"name":"Alpha staff","email":"staff@companies.test","initial_password":"Staff@Secure123"})
    assert staff.status_code == 201
    s=platform["client"]();login(s,"alpha","staff@companies.test","Staff@Secure123")
    assert get(s,"alpha","/workspaces/current").status_code == 403
    assert get(s,"alpha","/plans").status_code == 200
    assert get(s,"bravo","/plans").status_code == 401


def test_provisioning_failure_rolls_back_schema_and_registry(platform, monkeypatch):
    with platform["factory"]() as db:
        before=set(db.scalars(text("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'bl_company_%'")))
        def fail(*args, **kwargs): raise RuntimeError("Injected migration failure")
        monkeypatch.setattr("app.services.workspaces.command.upgrade",fail)
        with pytest.raises(RuntimeError, match="Injected"):
            provision_workspace(db, WorkspaceSignup(company_name="Failure",slug="failure",admin_name="Owner",email="failure@companies.test",password=PASSWORD))
        assert db.scalar(select(Workspace.id).where(Workspace.slug=="failure")) is None
        assert set(db.scalars(text("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'bl_company_%'")))==before


def test_simultaneous_duplicate_company_creates_one_schema(platform):
    clients=[platform["client"](),platform["client"]()]
    with platform["factory"]() as db:
        before=set(db.scalars(text("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'bl_company_%'")))
    payload={"company_name":"Same company","slug":"same-company","admin_name":"Owner","email":"same@companies.test","password":PASSWORD}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda client: post(client,"brightloop","/workspaces",payload),clients))
    assert sorted(r.status_code for r in results)==[201,409]
    with platform["factory"]() as db:
        after=set(db.scalars(text("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'bl_company_%'")))
        assert len(after-before)==1


def test_reset_token_and_session_revocation_are_company_bound(platform, monkeypatch):
    a,b=platform["client"](),platform["client"]()
    signup(a,"alpha");signup(b,"bravo");login(a,"alpha");login(b,"bravo")
    tokens={}
    def capture(email,name,token,workspace): tokens[workspace]=token; return True
    monkeypatch.setattr("app.services.auth.send_password_reset_email",capture)
    assert post(a,"alpha","/auth/forgot-password",{"email":"owner@companies.test"}).status_code==202
    payload={"token":tokens["alpha"],"new_password":"Changed@Secure123"}
    assert post(b,"bravo","/auth/reset-password",payload).status_code in (400,422)
    assert post(a,"alpha","/auth/reset-password",payload).status_code==200
    assert get(a,"alpha","/auth/me").status_code==401
    assert get(b,"bravo","/auth/me").status_code==200
    login(a,"alpha",password="Changed@Secure123")


def test_company_migration_and_billing_clis_retain_each_workspace(platform):
    a, b = platform["client"](), platform["client"]()
    signup(a, "alpha"); signup(b, "bravo"); login(a, "alpha"); login(b, "bravo")
    with platform["factory"]() as db:
        root_schema = db.scalar(text("SELECT current_schema()"))
    url = make_url(get_settings().TEST_DATABASE_URL)
    env = os.environ.copy()
    root = Path(__file__).resolve().parents[2]
    env.update(DATABASE_URL=url.update_query_dict({"options": f"-csearch_path={root_schema}"})
               .render_as_string(hide_password=False), PYTHONPATH=str(root / "backend"))

    def run(script, *arguments):
        result = subprocess.run([sys.executable, str(root / "scripts" / script), *arguments],
                                cwd=root, env=env, capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, f"{script} failed with exit {result.returncode}"
        return result.stdout

    assert "Platform and 2 company schemas are current." in run("migrate_workspaces.py")
    output = run("run_scheduler.py", "--once")
    jobs = [ast.literal_eval(line) for line in output.splitlines() if line.startswith("{'workspace':")]
    assert {job["workspace"] for job in jobs} == {"brightloop", "alpha", "bravo"}
    assert all(job["state"] == "COMPLETED" for job in jobs)
    for client, slug in ((a, "alpha"), (b, "bravo")):
        runs = get(client, slug, "/billing-runs").json()
        assert runs["total"] == 1 and runs["scheduler"]["state"] == "STOPPED"
    run("run_billing.py", "--workspace", "alpha")
    assert get(a, "alpha", "/billing-runs").json()["total"] == 2
    assert get(b, "bravo", "/billing-runs").json()["total"] == 1
