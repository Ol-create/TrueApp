# app/schemas.py
from pydantic import BaseModel, Field, HttpUrl
from typing import Optional
import uuid
import datetime


# --- Request Model ---
class CompanySignupRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, description="Unique company name")
    webhook_url: Optional[HttpUrl] = Field(None, description="Optional webhook endpoint for callbacks")


# --- Response Model ---
class CompanyResponse(BaseModel):
    id: uuid.UUID
    name: str
    sandbox_api_key: str
    sandbox_api_secret: str
    live_api_key: str
    live_api_secret: str
    is_active: bool
    is_verified: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime

    class Config:
        orm_mode = True
