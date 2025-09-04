from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import uuid
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.place import Place
from app.models.user_place import UserPlace
from app.models.schedule import Schedule
from app.schemas.unified_schedule import UnifiedScheduleCreate, UnifiedScheduleResponse
from app.services.geocoding import geocoding_service
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("", response_model=UnifiedScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_unified_schedule(
    schedule_data: UnifiedScheduleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    통합 장소+스케줄 등록 API
    프론트엔드에서 주소와 시간만 보내면 백엔드에서 모든 처리를 담당합니다.
    
    처리 과정:
    1. 카카오 API로 주소 → 좌표 변환
    2. places 테이블에서 동일 주소 검색 (없으면 생성, 있으면 재사용)
    3. user_places에 사용자별 장소 등록 (중복 방지)
    4. schedules에 스케줄 등록
    """
    
    try:
        # 1. 카카오 API로 주소를 좌표로 변환
        coordinates = await geocoding_service.address_to_coordinates(schedule_data.address)
        
        if coordinates is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "GEOCODING_FAILED",
                        "message": "입력한 주소를 좌표로 변환할 수 없습니다. 정확한 도로명주소를 입력해주세요.",
                        "address": schedule_data.address
                    }
                }
            )
        
        latitude, longitude = coordinates
        
        # 2. places 테이블에서 동일한 주소로 이미 등록된 장소가 있는지 확인
        existing_place_result = await db.execute(
            select(Place).where(Place.address == schedule_data.address)
        )
        existing_place = existing_place_result.scalar_one_or_none()
        
        if existing_place:
            # 기존 장소가 있으면 재사용
            logger.info(f"Reusing existing place for address: '{schedule_data.address}'")
            place = existing_place
        else:
            # 새로운 주소면 places 테이블에 새 장소 생성
            place = Place(
                address=schedule_data.address,
                latitude=latitude,
                longitude=longitude,
                timezone=schedule_data.timezone
            )
            
            db.add(place)
            await db.commit()
            await db.refresh(place)
            
            logger.info(f"Created new place at address '{schedule_data.address}' -> ({latitude}, {longitude})")
        
        # 3. user_places에 사용자별 장소 등록 (중복 확인)
        existing_user_place_result = await db.execute(
            select(UserPlace).where(
                and_(
                    UserPlace.user_id == current_user.id,
                    UserPlace.place_id == place.id
                )
            )
        )
        existing_user_place = existing_user_place_result.scalar_one_or_none()
        
        if existing_user_place:
            # 이미 등록된 장소면 기존 user_place 사용
            user_place = existing_user_place
            logger.info(f"User {current_user.email} already has this place registered")
        else:
            # 새로 user_places에 등록
            user_place = UserPlace(
                user_id=current_user.id,
                place_id=place.id,
                name=schedule_data.place_name,
                description=schedule_data.place_description
            )
            
            db.add(user_place)
            await db.commit()
            await db.refresh(user_place)
            
            logger.info(f"User {current_user.email} registered new place '{schedule_data.place_name}'")
        
        # 4. 스케줄 중복 확인
        existing_schedule_result = await db.execute(
            select(Schedule).where(
                and_(
                    Schedule.user_id == current_user.id,
                    Schedule.place_id == place.id,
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
                        "message": f"{schedule_data.scheduled_date} 날짜에 해당 장소의 스케줄이 이미 등록되어 있습니다",
                        "existing_arrival_time": str(existing_schedule.arrival_time),
                        "place_name": user_place.name
                    }
                }
            )
        
        # 5. 새 스케줄 생성
        new_schedule = Schedule(
            user_id=current_user.id,
            place_id=place.id,
            scheduled_date=schedule_data.scheduled_date,
            arrival_time=schedule_data.arrival_time
        )
        
        db.add(new_schedule)
        await db.commit()
        await db.refresh(new_schedule)
        
        logger.info(f"User {current_user.email} created schedule for '{user_place.name}' on {schedule_data.scheduled_date} at {schedule_data.arrival_time}")
        
        # 6. 통합 응답 생성
        return UnifiedScheduleResponse(
            schedule_id=new_schedule.id,
            user_place_id=user_place.id,
            place_id=place.id,
            place_name=user_place.name,
            place_description=user_place.description,
            address=place.address,
            latitude=place.latitude,
            longitude=place.longitude,
            scheduled_date=new_schedule.scheduled_date,
            arrival_time=new_schedule.arrival_time,
            timezone=place.timezone,
            created_at=new_schedule.created_at
        )
        
    except HTTPException:
        # HTTPException은 그대로 재전파
        raise
    except Exception as e:
        # 기타 예외 처리
        logger.error(f"Error creating unified schedule: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "UNIFIED_SCHEDULE_ERROR",
                    "message": "스케줄 등록 중 오류가 발생했습니다"
                }
            }
        )


@router.get("", response_model=List[UnifiedScheduleResponse])
async def get_user_schedules(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """사용자의 모든 스케줄 목록 조회 (장소 정보 포함)"""
    
    # 사용자의 모든 스케줄을 장소 정보와 함께 조회
    result = await db.execute(
        select(Schedule, UserPlace, Place)
        .join(UserPlace, 
            and_(
                Schedule.user_id == UserPlace.user_id,
                Schedule.place_id == UserPlace.place_id
            )
        )
        .join(Place, UserPlace.place_id == Place.id)
        .where(Schedule.user_id == current_user.id)
        .order_by(Schedule.scheduled_date.desc(), Schedule.arrival_time.desc())
    )
    
    schedules = []
    for schedule, user_place, place in result.all():
        schedules.append(UnifiedScheduleResponse(
            schedule_id=schedule.id,
            user_place_id=user_place.id,
            place_id=place.id,
            place_name=user_place.name,
            place_description=user_place.description,
            address=place.address,
            latitude=place.latitude,
            longitude=place.longitude,
            scheduled_date=schedule.scheduled_date,
            arrival_time=schedule.arrival_time,
            timezone=place.timezone,
            created_at=schedule.created_at
        ))
    
    return schedules