"""Run release browsers against an isolated, disposable PostgreSQL schema.

Requires a built frontend, Chrome and Mailpit. Refuses occupied application ports.
Never changes private env files or development records. Own schema is removed.
"""
import json
import argparse
import os
from pathlib import Path
import socket
import re
import subprocess
import sys
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.core.config import get_settings
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from benchmark_pages import source_fingerprint


def run():
    url = make_url(get_settings().TEST_DATABASE_URL or "")
    assert url.database == "brightloop_test" and url.host in {"127.0.0.1", "localhost"}
    assert url.username == "brightloop_test" and not url.query
    for port in (8000, 3000):
        with socket.socket() as probe:
            assert probe.connect_ex(("127.0.0.1", port)) != 0, f"Port {port} is occupied"
    with urllib.request.urlopen("http://127.0.0.1:8025/api/v1/messages", timeout=5) as response:
        assert response.status == 200
    schema = "brightloop_audit_" + uuid.uuid4().hex
    source = create_engine(url)
    env = os.environ.copy()
    env.update(DATABASE_URL=url.update_query_dict({"options": f"-csearch_path={schema}"}).render_as_string(hide_password=False),
               PYTHONPATH=str(ROOT / "backend"), BRIGHTLOOP_AUDIT_SCHEMA=schema,
               FRONTEND_ORIGIN="http://localhost:3000", APP_ENV="development")
    parser = argparse.ArgumentParser()
    parser.add_argument("--runners", nargs="+")
    parser.add_argument("--output", default="release-verification")
    options = parser.parse_args()
    assert options.output.replace("-", "").isalnum()
    output = ROOT / "test-results" / options.output
    output.mkdir(parents=True, exist_ok=True)
    fingerprint = source_fingerprint()
    build_id = (ROOT / "frontend/.next/BUILD_ID").read_text(encoding="utf-8").strip()
    processes, handles, results = [], [], []
    with source.begin() as db:
        db.execute(text(f"CREATE SCHEMA {schema}"))
    try:
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=ROOT / "backend", env=env, check=True)
        commands = [([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--no-access-log"], ROOT),
                    (["C:/Program Files/nodejs/node.exe", "node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", "3000"], ROOT / "frontend")]
        for index, (args, cwd) in enumerate(commands):
            log = (output / f"server-{index}.log").open("w", encoding="utf-8")
            handles.append(log)
            processes.append(subprocess.Popen(args, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0))
        for address in ("http://127.0.0.1:8000/ready", "http://127.0.0.1:3000/login"):
            for attempt in range(60):
                try:
                    with urllib.request.urlopen(address, timeout=2) as response:
                        if response.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Local verification service did not become ready")
        runners = ["test_browser_journeys", "test_catalog_journeys", "test_subscription_journeys",
                   "test_operational_lifecycle", "test_billing_journeys", "test_payment_journeys",
                   "test_reporting_journeys", "test_evaluator_demo", "test_discount_management", "test_company_journeys", "test_collection_journeys",
                   "test_admin_choices", "test_form_protection", "test_keyboard_journeys",
                   "test_money_journeys", "test_hardening_journeys", "audit_accessibility",
                   "review_accessibility_incomplete"]
        if options.runners:
            assert set(options.runners) <= set(runners + ["test_discount_management", "test_company_journeys"])
            runners = options.runners
        if any(runner in runners for runner in ("audit_accessibility", "review_accessibility_incomplete")):
            prerequisites = ["test_browser_journeys", "test_payment_journeys", "test_admin_choices"]
            runners = prerequisites + [runner for runner in runners if runner not in prerequisites]
        for runner in runners:
            with (output / f"{runner}.log").open("w", encoding="utf-8") as log:
                result = subprocess.run([sys.executable, "-u", str(ROOT / "scripts" / f"{runner}.py")],
                                        cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            results.append({"runner": runner, "exit_code": result.returncode})
            print(f"{runner}: {'PASS' if result.returncode == 0 else 'FAIL'}", flush=True)
            if result.returncode:
                raise RuntimeError(f"{runner} failed; inspect its ignored log")
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
                else:
                    process.terminate(); process.wait(timeout=10)
        for handle in handles:
            handle.close()
        with source.begin() as db:
            table = f'{schema}.workspaces'
            tenants = list(db.scalars(text(f'SELECT schema_name FROM "{schema}".workspaces WHERE schema_name <> :root'), {"root": schema})) if db.scalar(text("SELECT to_regclass(:table)"), {"table": table}) else []
            for tenant in tenants:
                assert re.fullmatch(r"bl_company_[a-f0-9]{32}", tenant)
                db.execute(text(f'DROP SCHEMA "{tenant}" CASCADE'))
            db.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        source.dispose()
        (output / "results.json").write_text(json.dumps({"results": results, "own_schema_removed": True, "company_schemas_removed": len(tenants), "source_sha256": fingerprint, "source_unchanged": fingerprint == source_fingerprint(), "frontend_build_id": build_id}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    run()
