from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
import uuid


class PlaceBase(BaseModel):
    """장소 기본 스키마 (순수 장소 정보만)"""
    address: str = Field(..., min_length=1, max_length=500)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    radius_meters: int = Field(..., gt=0)
    timezone: str = Field(default="Asia/Seoul")


class PlaceCreateByAddress(BaseModel):
    """주소 기반 사용자 장소 등록 스키마"""
    name: str = Field(..., min_length=1, max_length=255)  # 사용자가 지은 이름
    description: Optional[str] = None  # 사용자 설명
    address: str = Field(..., min_length=1, max_length=500)  # 도로명 주소
    radius_meters: int = Field(default=50, gt=0)
    timezone: str = Field(default="Asia/Seoul")


class UserPlaceResponse(BaseModel):
    """사용자별 장소 응답 스키마"""
    id: uuid.UUID
    name: str  # 사용자가 지은 이름
    description: Optional[str]  # 사용자 설명
    address: str  # 도로명 주소
    latitude: float
    longitude: float
    radius_meters: int
    timezone: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class PlaceCreate(PlaceBase):
    """좌표 기반 장소 생성 스키마 (기존 호환성)"""
    pass


class PlaceResponse(PlaceBase):
    """순수 장소 응답 스키마"""
    id: uuid.UUID
    created_at: datetime
    
    class Config:
        from_attributes = True