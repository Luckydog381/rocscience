"""
Authentication API Request/Response Schemas
"""
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
from datetime import datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


class CreateUserRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8)
    permissions: List[str] = Field(default=[])


class UpdateUserRequest(BaseModel):
    email: Optional[EmailStr] = None
    permissions: Optional[List[str]] = None
    is_active: Optional[bool] = None


class ApiKeyResponse(BaseModel):
    api_key: str
    created_at: datetime