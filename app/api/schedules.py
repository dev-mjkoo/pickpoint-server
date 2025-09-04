from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import uuid
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.place import Place
from app.models.user_place import UserPlace
from app.models.schedule import Schedule
from app.schemas.schedule import ScheduleCreate, ScheduleResponse
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{place_id}/schedules", response_model=List[ScheduleResponse])
async def get_user_place_schedules(
    place_id: uuid.UUID = Path(..., description="장소 ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """사용자의 특정 장소 스케줄 목록 조회"""
    # 1. 장소 존재 여부 확인
    place_result = await db.execute(
        select(Place).where(Place.id == place_id)
    )
    place = place_result.scalar_one_or_none()
    
    if not place:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": {
                    "code": "PLACE_NOT_FOUND",
                    "message": "장소를 찾을 수 없습니다"
                }
            }
        )
    
    # 2. 사용자가 해당 장소를 등록했는지 확인 (소유권 검증)
    user_place_result = await db.execute(
        select(UserPlace).where(
            and_(
                UserPlace.user_id == current_user.id,
                UserPlace.place_id == place_id
            )
        )
    )
    user_place = user_place_result.scalar_one_or_none()
    
    if not user_place:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": {
                    "code": "PLACE_NOT_OWNED",
                    "message": "해당 장소에 대한 권한이 없습니다. 먼저 장소를 등록해주세요.",
                    "place_address": place.address
                }
            }
        )
    
    # 3. 사용자의 해당 장소 스케줄 조회 (최신순)
    schedules_result = await db.execute(
        select(Schedule)
        .where(
            and_(
                Schedule.place_id == place_id,
                Schedule.user_id == current_user.id
            )
        )
        .order_by(Schedule.scheduled_date.desc(), Schedule.arrival_time.desc())
    )
    schedules = schedules_result.scalars().all()
    
    return schedules


@router.post("/{place_id}/schedules", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_place_schedule(
    place_id: uuid.UUID = Path(..., description="장소 ID"),
    schedule_data: ScheduleCreate = ...,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """장소에 새 도착 스케줄 등록"""
    try:
        # 1. 장소 존재 여부 확인
        place_result = await db.execute(
            select(Place).where(Place.id == place_id)
        )
        place = place_result.scalar_one_or_none()
        
        if not place:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "error": {
                        "code": "PLACE_NOT_FOUND",
                        "message": "장소를 찾을 수 없습니다"
                    }
                }
            )
        
        # 2. 사용자가 해당 장소를 등록했는지 확인 (소유권 검증)
        user_place_result = await db.execute(
            select(UserPlace).where(
                and_(
                    UserPlace.user_id == current_user.id,
                    UserPlace.place_id == place_id
                )
            )
        )
        user_place = user_place_result.scalar_one_or_none()
        
        if not user_place:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": {
                        "code": "PLACE_NOT_OWNED",
                        "message": "해당 장소에 대한 권한이 없습니다. 먼저 장소를 등록해주세요.",
                        "place_address": place.address
                    }
                }
            )
        
        # 중복 스케줄 확인 (같은 날짜, 같은 장소)
        existing_schedule_result = await db.execute(
            select(Schedule).where(
                and_(
                    Schedule.user_id == current_user.id,
                    Schedule.place_id == place_id,
                    Schedule.scheduled_date == schedule_data.scheduled_date
                )
            )
        )
        existing_schedule = existing_schedule_result.scalar_one_or_none()
        
        if existing_schedule:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "SCHEDULE_ALREADY_EXISTS",
                        "message": f"{schedule_data.scheduled_date} 날짜에 이미 스케줄이 등록되어 있습니다",
                        "existing_arrival_time": str(existing_schedule.arrival_time)
                    }
                }
            )
        
        # 새 스케줄 생성
        new_schedule = Schedule(
            user_id=current_user.id,
            place_id=place_id,
            scheduled_date=schedule_data.scheduled_date,
            arrival_time=schedule_data.arrival_time
        )
        
        db.add(new_schedule)
        await db.commit()
        await db.refresh(new_schedule)
        
        logger.info(f"User {current_user.email} created schedule for place {place_id} on {schedule_data.scheduled_date} at {schedule_data.arrival_time}")
        return new_schedule
        
    except HTTPException:
        # HTTPException은 그대로 재전파
        raise
    except Exception as e:
        # 기타 예외 처리
        logger.error(f"Error creating schedule: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "SCHEDULE_CREATION_ERROR",
                    "message": "스케줄 생성 중 오류가 발생했습니다"
                }
            }
        )