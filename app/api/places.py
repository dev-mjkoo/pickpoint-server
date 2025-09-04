from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import uuid
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.place import Place
from app.models.user_place import UserPlace
from app.schemas.place import PlaceCreate, PlaceCreateByAddress, PlaceResponse, UserPlaceResponse
from app.services.geocoding import geocoding_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("", response_model=List[UserPlaceResponse])
async def get_user_places(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """사용자가 등록한 장소 목록 조회"""
    result = await db.execute(
        select(UserPlace, Place)
        .join(Place, UserPlace.place_id == Place.id)
        .where(UserPlace.user_id == current_user.id)
        .order_by(UserPlace.created_at.desc())
    )
    
    user_places = []
    for user_place, place in result.all():
        user_places.append(UserPlaceResponse(
            id=user_place.id,
            name=user_place.name,
            description=user_place.description,
            address=place.address,
            latitude=place.latitude,
            longitude=place.longitude,
            radius_meters=place.radius_meters,
            timezone=place.timezone,
            created_at=user_place.created_at
        ))
    
    return user_places


@router.get("/{place_id}", response_model=PlaceResponse)
async def get_place(
    place_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """특정 장소 조회"""
    result = await db.execute(
        select(Place).where(Place.id == place_id)
    )
    place = result.scalar_one_or_none()
    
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
    
    return place


@router.post("", response_model=PlaceResponse, status_code=status.HTTP_201_CREATED)
async def create_place(
    place_data: PlaceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """새 장소 등록"""
    new_place = Place(**place_data.model_dump())
    
    db.add(new_place)
    await db.commit()
    await db.refresh(new_place)
    
    return new_place


@router.post("/by-address", response_model=UserPlaceResponse, status_code=status.HTTP_201_CREATED)
async def create_place_by_address(
    place_data: PlaceCreateByAddress,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """주소 기반 사용자 장소 등록 - 기존 장소 재사용으로 API 호출 최적화"""
    
    try:
        # 1. 동일한 주소로 이미 등록된 장소가 있는지 확인
        existing_place_result = await db.execute(
            select(Place).where(Place.address == place_data.address)
        )
        existing_place = existing_place_result.scalar_one_or_none()
        
        if existing_place:
            # 기존 장소가 있으면 API 호출 없이 재사용
            logger.info(f"Reusing existing place for address: '{place_data.address}'")
            place = existing_place
        else:
            # 새로운 주소면 카카오 API로 좌표 변환
            coordinates = await geocoding_service.address_to_coordinates(place_data.address)
            
            if coordinates is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": {
                            "code": "GEOCODING_FAILED",
                            "message": "입력한 주소를 좌표로 변환할 수 없습니다. 정확한 도로명주소를 입력해주세요.",
                            "address": place_data.address
                        }
                    }
                )
            
            latitude, longitude = coordinates
            
            # 새 장소 생성 (순수 장소 정보만)
            place = Place(
                address=place_data.address,
                latitude=latitude,
                longitude=longitude,
                radius_meters=place_data.radius_meters,
                timezone=place_data.timezone
            )
            
            db.add(place)
            await db.commit()
            await db.refresh(place)
            
            logger.info(f"Created new place at address '{place_data.address}' -> ({latitude}, {longitude})")
        
        # 2. 사용자별 장소 등록 확인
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
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": {
                        "code": "PLACE_ALREADY_REGISTERED", 
                        "message": "이미 등록된 장소입니다",
                        "user_place_name": existing_user_place.name,
                        "address": place.address
                    }
                }
            )
        
        # 3. 사용자별 장소 등록 (개인화 정보 포함)
        user_place = UserPlace(
            user_id=current_user.id,
            place_id=place.id,
            name=place_data.name,
            description=place_data.description
        )
        
        db.add(user_place)
        await db.commit()
        await db.refresh(user_place)
        
        logger.info(f"User {current_user.email} registered place '{place_data.name}' at '{place.address}'")
        
        # 응답 생성
        return UserPlaceResponse(
            id=user_place.id,
            name=user_place.name,
            description=user_place.description,
            address=place.address,
            latitude=place.latitude,
            longitude=place.longitude,
            radius_meters=place.radius_meters,
            timezone=place.timezone,
            created_at=user_place.created_at
        )
        
    except HTTPException:
        # HTTPException은 그대로 재전파
        raise
    except Exception as e:
        # 기타 예외 처리
        logger.error(f"Error registering place by address: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": {
                    "code": "PLACE_REGISTRATION_ERROR",
                    "message": "장소 등록 중 오류가 발생했습니다"
                }
            }
        )