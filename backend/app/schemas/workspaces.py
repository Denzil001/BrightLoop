import uuid
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.schemas.validation import required_text
from app.schemas.auth import EMAIL_REGEX


class WorkspacePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    slug: str


class WorkspaceSignup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company_name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=3, max_length=48, pattern=r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
    admin_name: str = Field(min_length=1, max_length=255)
    email: str = Field(max_length=255)
    password: str = Field(max_length=128)
    _text = field_validator("company_name", "admin_name", mode="before")(required_text)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        value = value.strip().lower()
        if not EMAIL_REGEX.fullmatch(value):
            raise ValueError("Invalid email address format.")
        return value


class IssuerDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tax_id: str = Field(default="", max_length=255)
    email: str = Field(default="", max_length=255)
    phone: str = Field(default="", max_length=64)
    address_line1: str = Field(default="", max_length=255)
    address_line2: str = Field(default="", max_length=255)
    city: str = Field(default="", max_length=128)
    state: str = Field(default="", max_length=128)
    postal_code: str = Field(default="", max_length=32)
    country: str = Field(default="", max_length=64)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        return WorkspaceSignup.valid_email(value) if value else ""


class WorkspaceSettings(WorkspacePublic):
    issuer: IssuerDetails
    version: int


class WorkspaceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=255)
    issuer: IssuerDetails
    expected_version: int = Field(ge=1)
    _text = field_validator("name", mode="before")(required_text)
