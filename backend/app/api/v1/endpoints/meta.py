from fastapi import APIRouter, Depends
from app.api.deps import get_app_settings, get_current_db, get_current_user
from sqlalchemy.orm import Session
from app.services.workspaces import issuer_for
from app.core.config import Settings
from app.schemas.common import CompanyMetaResponse

router = APIRouter()


@router.get("/meta", response_model=CompanyMetaResponse)
def get_company_meta(settings: Settings = Depends(get_app_settings), db: Session = Depends(get_current_db), user=Depends(get_current_user)):
    issuer = issuer_for(db)
    return CompanyMetaResponse(
        company_name=issuer["name"],
        company_tax_id=issuer["tax_id"],
        company_email=issuer["email"],
        company_phone=issuer["phone"],
        default_currency=settings.DEFAULT_CURRENCY,
        timezone=settings.TIMEZONE,
    )
