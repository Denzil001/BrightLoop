from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_db, require_role, verify_csrf, verify_origin, verify_preauth_csrf
from app.db.session import get_db
from app.models.users import User
from app.models.workspaces import Workspace
from app.schemas.workspaces import WorkspacePublic, WorkspaceSettings, WorkspaceSignup, WorkspaceUpdate
from app.services.auth import check_rate_limit
from app.services.workspaces import provision_workspace, resolve_workspace

router = APIRouter()


@router.post("", response_model=WorkspacePublic, status_code=201,
             dependencies=[Depends(verify_origin), Depends(verify_preauth_csrf)])
def create_workspace(payload: WorkspaceSignup, request: Request, db: Session = Depends(get_db)):
    check_rate_limit("company_signup", request.client.host if request.client else "unknown", 5, 300, db)
    return provision_workspace(db, payload)


@router.get("/current", response_model=WorkspaceSettings)
def current_workspace(db: Session = Depends(get_current_db), root: Session = Depends(get_db),
                      _: User = Depends(require_role(["ADMIN"]))):
    return resolve_workspace(root, db.info.get("workspace_slug", "brightloop"))


@router.patch("/current", response_model=WorkspaceSettings, dependencies=[Depends(verify_csrf)])
def update_workspace(payload: WorkspaceUpdate, db: Session = Depends(get_current_db),
                     root: Session = Depends(get_db), _: User = Depends(require_role(["ADMIN"]))):
    slug = db.info.get("workspace_slug", "brightloop")
    workspace = root.scalar(select(Workspace).where(Workspace.slug == slug, Workspace.active.is_(True))
                            .with_for_update().execution_options(populate_existing=True))
    if workspace is None:
        raise HTTPException(404, "Company workspace not found.")
    if workspace.version != payload.expected_version:
        raise HTTPException(409, "Company details changed. Refresh before saving.")
    workspace.name, workspace.issuer = payload.name, payload.issuer.model_dump()
    workspace.version += 1
    root.commit()
    root.refresh(workspace)
    return workspace


@router.get("/{slug}", response_model=WorkspacePublic)
def public_workspace(slug: str, db: Session = Depends(get_db)):
    return resolve_workspace(db, slug)
