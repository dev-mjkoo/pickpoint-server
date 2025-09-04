from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum
import uuid


class CheckinEligibilityReason(str, Enum):
    """체크인 가능 여부 이유"""
    ELIGIBLE = "ELIGIBLE"
    LOCATION_TOO_FAR = "LOCATION_TOO_FAR"
    TIME_WINDOW_CLOSED = "TIME_WINDOW_CLOSED"
    ALREADY_CHECKED_IN = "ALREADY_CHECKED_IN"


class CheckinEligibility(BaseModel):
    """체크인 가능 여부 응답"""
    eligible: bool
    reason: CheckinEligibilityReason
    distance_meters: Optional[float] = None
    next_eligible_time: Optional[datetime] = None
    expected_spin_rewards: Optional[int] = Field(None, description="체크인 시 예상 룰렛 기회 (1: 지각 예상, 2: 정시 예상)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "eligible": True,
                "reason": "ELIGIBLE",
                "distance_meters": 15.5,
                "next_eligible_time": None,
                "expected_spin_rewards": 2
            },
            "description": "체크인 자격 확인 응답. expected_spin_rewards는 현재 시간 기준 예상 룰렛 기회 수"
        }


class CheckinRequest(BaseModel):
    """체크인 요청"""
    place_id: uuid.UUID
    latitude: float = Field(..., ge=-90, le=90, description="사용자 현재 위도")
    longitude: float = Field(..., ge=-180, le=180, description="사용자 현재 경도")
    
    class Config:
        json_schema_extra = {
            "example": {
                "place_id": "123e4567-e89b-12d3-a456-426614174000",
                "latitude": 37.5665,
                "longitude": 126.9780
            },
            "description": "체크인 요청. 서버 시간 기준으로 체크인 처리됩니다. 도착 시간에 따라 룰렛 기회 차등 지급 (정시: 2회, 지각: 1회)"
        }


class CheckinResponse(BaseModel):
    """체크인 응답"""
    id: uuid.UUID
    user_id: uuid.UUID
    place_id: uuid.UUID
    latitude: float
    longitude: float
    distance_meters: float
    created_at: datetime
    spin_rewards: Optional[int] = Field(None, description="획득한 룰렛 기회 (1: 지각, 2: 정시)")
    already_completed: bool = Field(False, description="이미 완료된 체크인인지 여부 (중복 체크인시 true)")
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "user_id": "123e4567-e89b-12d3-a456-426614174001",
                "place_id": "123e4567-e89b-12d3-a456-426614174002",
                "latitude": 37.5665,
                "longitude": 126.9780,
                "distance_meters": 15.5,
                "created_at": "2025-09-05T14:25:00",
                "spin_rewards": 2,
                "already_completed": False
            },
            "description": "체크인 완료 응답. spin_rewards는 도착 시간에 따라 1(지각) 또는 2(정시) 지급. already_completed는 중복 체크인 여부"
        }