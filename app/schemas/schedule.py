from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime, time, date
import uuid


class ScheduleBase(BaseModel):
    """스케줄 기본 스키마"""
    scheduled_date: date = Field(..., description="도착 예정 날짜 (YYYY-MM-DD)", example="2025-09-01")
    arrival_time: time = Field(..., description="도착 예정 시간 (HH:MM)", example="14:30")
    
    @validator('scheduled_date')
    def validate_scheduled_date(cls, v):
        """예정 날짜는 오늘 이후여야 함"""
        today = date.today()
        if v < today:
            raise ValueError('예정 날짜는 오늘 이후여야 합니다')
        return v
    
    class Config:
        json_encoders = {
            time: lambda v: v.strftime('%H:%M') if v else None,  # 시:분만 표시
        }
        json_schema_extra = {
            "example": {
                "scheduled_date": "2025-09-01",
                "arrival_time": "14:30"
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


class ScheduleCreate(ScheduleBase):
    """스케줄 생성 스키마"""
    pass


class ScheduleResponse(ScheduleBase):
    """스케줄 응답 스키마"""
    id: uuid.UUID
    user_id: uuid.UUID
    place_id: uuid.UUID
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            time: lambda v: v.strftime('%H:%M') if v else None,  # 시:분만 표시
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