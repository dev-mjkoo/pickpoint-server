from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
import uuid


class UserBase(BaseModel):
    """사용자 기본 스키마"""
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=100)


class UserCreate(UserBase):
    """사용자 생성 스키마"""
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    """로그인 스키마"""
    email: EmailStr
    password: str


class UserResponse(UserBase):
    """사용자 응답 스키마"""
    id: uuid.UUID
    is_active: bool
    spins_balance: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class AuthTokens(BaseModel):
    """인증 토큰 응답 스키마"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"