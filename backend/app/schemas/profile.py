from pydantic import BaseModel, ConfigDict, Field
from app.models.entities import AccountRole, VerificationStatus

class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    preferred_language: str | None = Field(default=None, min_length=2, max_length=12)

class ProfileBootstrap(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)

class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    display_name: str | None
    preferred_language: str
    account_role: AccountRole
    advocate_verification: VerificationStatus
    is_active: bool
