"""Trusted workspace resolution and atomic schema/admin provisioning."""
from pathlib import Path
import re
import uuid
import threading
from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings
from app.core.security import hash_password, normalize_email, validate_password_complexity
from app.models.users import User
from app.models.workspaces import Workspace

DEFAULT_SLUG = "brightloop"
_PROVISION_LOCK = threading.RLock()


def workspace_info(workspace):
    return {"workspace_id": str(workspace.id), "workspace_slug": workspace.slug,
            "workspace_name": workspace.name, "tenant_schema": workspace.schema_name,
            "issuer": {"name": workspace.name, **workspace.issuer}}


def resolve_workspace(db, slug):
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug) or len(slug) > 48:
        raise HTTPException(404, "Company workspace not found. Check the workspace name.")
    workspace = db.scalar(select(Workspace).where(Workspace.slug == slug, Workspace.active.is_(True)))
    if workspace is None:
        raise HTTPException(404, "Company workspace not found. Check the workspace name.")
    return workspace


def scoped_factory(bind, info):
    return sessionmaker(bind=bind, info=dict(info), expire_on_commit=True)


def provision_workspace(db, payload):
    valid, message = validate_password_complexity(payload.password)
    if not valid:
        raise HTTPException(422, message)
    if payload.slug in {"brightloop", "app", "portal", "api", "admin", "login", "register", "system", "current"}:
        raise HTTPException(409, "Choose a different workspace name.")
    if db.scalar(select(Workspace.id).where(Workspace.slug == payload.slug)):
        raise HTTPException(409, "This workspace name is already taken.")
    root_schema = db.scalar(text("SELECT current_schema()"))
    schema = "bl_company_" + uuid.uuid4().hex
    # PostgreSQL DDL, migrations, admin and registry row share this transaction.
    # Do not issue a separate engine/connection or commit during provisioning.
    try:
        db.execute(text("SELECT pg_advisory_xact_lock(9452186001)"))
        db.execute(text(f'CREATE SCHEMA "{schema}"'))
        db.execute(text("SELECT set_config('search_path', :schema, true)"), {"schema": schema})
        cfg = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
        cfg.attributes.update(connection=db.connection(), tenant_only=True, quiet_embedded=True)
        with _PROVISION_LOCK:
            command.upgrade(cfg, "head")
        admin = User(name=payload.admin_name, email_normalized=normalize_email(payload.email),
                     password_hash=hash_password(payload.password), role="ADMIN", active=True)
        db.add(admin)
        db.flush()
        db.execute(text("SELECT set_config('search_path', :schema, true)"), {"schema": root_schema})
        workspace = Workspace(slug=payload.slug, schema_name=schema, name=payload.company_name,
                              issuer={"email": normalize_email(payload.email)})
        db.add(workspace)
        db.commit()
        db.refresh(workspace)
        return workspace
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "This workspace name is already taken. Choose another.") from exc
    except Exception:
        db.rollback()
        raise


def issuer_for(db):
    issuer = db.info.get("issuer")
    if issuer is None:
        return get_settings().issuer_address_dict
    fields = ("name", "tax_id", "email", "phone", "address_line1", "address_line2", "city", "state", "postal_code", "country")
    return {key: issuer.get(key, "") for key in fields}


def active_workspace_factories(slug=None, legacy_only=False):
    """Fresh issuer metadata for every worker tick; no registry connection held."""
    from app.db.session import SessionLocal
    with SessionLocal() as root:
        query = select(Workspace).where(Workspace.active.is_(True)).order_by(Workspace.slug)
        if slug or legacy_only:
            query = query.where(Workspace.slug == (slug or DEFAULT_SLUG))
        records = list(root.scalars(query))
        if slug and not records:
            raise ValueError("Company workspace not found")
        return [(record.slug, scoped_factory(root.get_bind(), workspace_info(record))) for record in records]
