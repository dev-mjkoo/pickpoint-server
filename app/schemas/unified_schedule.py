from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime, time, date
import uuid


class UnifiedScheduleCreate(BaseModel):
    """통합 장소+스케줄 생성 스키마 (프론트엔드용)"""
    place_name: str = Field(..., min_length=1, max_length=255, description="장소 이름")
    place_description: Optional[str] = Field(None, description="장소 설명")
    address: str = Field(..., min_length=1, max_length=500, description="도로명 주소")
    scheduled_date: date = Field(..., description="도착 예정 날짜 (YYYY-MM-DD)")
    arrival_time: time = Field(..., description="도착 예정 시간 (HH:MM)")
    timezone: str = Field(default="Asia/Seoul", description="시간대")
    
    @validator('scheduled_date')
    def validate_scheduled_date(cls, v):
        """예정 날짜는 오늘 이후여야 함"""
        today = date.today()
        if v < today:
            raise ValueError('예정 날짜는 오늘 이후여야 합니다')
        return v
    
    class Config:
        json_encoders = {
            time: lambda v: v.strftime('%H:%M') if v else None,
        }
        json_schema_extra = {
            "example": {
                "place_name": "우리집",
                "place_description": "집",
                "address": "서울특별시 중구 명동길 26",
                "scheduled_date": "2025-09-01",
                "arrival_time": "14:30",
                "timezone": "Asia/Seoul"
            },
            "properties": {
                "arrival_time": {
                    "type": "string",
                    "format": "time", 
                    "pattern": "^([0-1][0-9]|2[0-3]):[0-5][0-9]$",
                    "example": "14:30",
                    "description": "도착 예정 시간 (HH:MM 형식, 24시간제)"
                }
            }
        }


class UnifiedScheduleResponse(BaseModel):
    """통합 스케줄 응답 스키마"""
    schedule_id: uuid.UUID
    user_place_id: uuid.UUID
    place_id: uuid.UUID
    place_name: str
    place_description: Optional[str]
    address: str
    latitude: float
    longitude: float
    scheduled_date: date
    arrival_time: time
    timezone: str
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            time: lambda v: v.strftime('%H:%M') if v else None,
        }
        json_schema_extra = {
            "properties": {
                "arrival_time": {
                    "type": "string",
                    "format": "time",
                    "pattern": "^([0-1][0-9]|2[0-3]):[0-5][0-9]$", 
                    "example": "14:30",
                    "description": "도착 예정 시간 (HH:MM 형식, 24시간제)"
                }
            }
        }