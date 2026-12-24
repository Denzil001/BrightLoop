"""Upgrade the platform root and every registered company schema safely."""
from pathlib import Path
import re
import sys
from alembic import command
from alembic.config import Config
from sqlalchemy import select, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.db.session import engine, SessionLocal
from app.models.workspaces import Workspace


def main():
    cfg = Config(str(ROOT / "backend/alembic.ini"))
    command.upgrade(cfg, "head")
    command.check(cfg)
    with SessionLocal() as db:
        root_schema = db.scalar(text("SELECT current_schema()"))
        companies = [(workspace.slug, workspace.schema_name) for workspace in db.scalars(select(Workspace))
                     if workspace.schema_name != root_schema]
    for slug, schema in companies:
        assert re.fullmatch(r"bl_company_[a-f0-9]{32}", schema)
        with engine.begin() as connection:
            connection.execute(text("SELECT set_config('search_path', :schema, true)"), {"schema": schema})
            tenant = Config(str(ROOT / "backend/alembic.ini"))
            tenant.attributes.update(connection=connection, tenant_only=True, quiet_embedded=True)
            command.upgrade(tenant, "head")
            command.check(tenant)
        print(f"Migrations verified: {slug}")
    print(f"Platform and {len(companies)} company schemas are current.")


if __name__ == "__main__":
    main()
