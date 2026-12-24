"""Register company workspaces without moving or changing existing domain data."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

revision = "f14b90c23e81"
down_revision = "e90c51fa2b73"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().config.attributes.get("tenant_only"):
        return
    op.create_table("workspaces",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("slug", sa.String(48), nullable=False, unique=True),
        sa.Column("schema_name", sa.String(63), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("issuer", postgresql.JSONB(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    from app.core.config import get_settings
    settings = get_settings()
    connection = op.get_bind()
    table = sa.table("workspaces", sa.column("id", sa.Uuid()), sa.column("slug"), sa.column("schema_name"),
        sa.column("name"), sa.column("issuer", postgresql.JSONB()), sa.column("active"), sa.column("version"))
    connection.execute(table.insert().values(id=uuid.UUID("68106924-a49b-4ecf-b203-bd3452c730a1"),
        slug="brightloop", schema_name=connection.scalar(sa.text("SELECT current_schema()")),
        name=settings.COMPANY_NAME, issuer={k: (v or "") for k, v in settings.issuer_address_dict.items() if k != "name"},
        active=True, version=1))


def downgrade():
    if not op.get_context().config.attributes.get("tenant_only"):
        if op.get_bind().scalar(sa.text("SELECT count(*) FROM workspaces WHERE schema_name <> current_schema()")):
            raise RuntimeError("Cannot remove the workspace registry while company schemas exist.")
        op.drop_table("workspaces")
