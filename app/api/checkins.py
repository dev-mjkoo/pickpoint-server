from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime
import uuid

from app.api.deps import get_db, get_current_user, get_idempotency_key
from app.models.user import User
from app.models.place import Place
from app.models.schedule import Schedule
from app.models.checkin import Checkin
from app.schemas.checkin import CheckinEligibility, CheckinRequest, CheckinResponse, CheckinEligibilityReason
from app.services.geo_time import check_schedule_eligibility, get_local_date
from app.services.spins import SpinsService
from app.core.idempotency import handle_idempotent_operation, idempotency_store

router = APIRouter()


@router.get("/eligibility", response_model=CheckinEligibility)
async def check_checkin_eligibility(
    placeId: uuid.UUID = Query(..., alias="placeId", description="체크인할 장소 ID"),
    lat: float = Query(..., alias="lat", description="현재 위도"),
    lng: float = Query(..., alias="lng", description="현재 경도"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """체크인 가능 여부 확인
    
    사용자의 현재 위치를 기준으로 체크인 가능 여부를 확인합니다.
    서버 시간(한국 시간 기준)으로 자동 체크인 처리됩니다.
    
    **체크인 가능 시간**: 도착 예정시간 30분 전 ~ 30분 후 (총 60분)
    
    **예상 룰렛 기회**:
    - 도착 예정시간 이전: 2회 (정시 도착 보너스)
    - 도착 예정시간 이후: 1회 (지각)
    
    **Returns**:
    - eligible: 체크인 가능 여부
    - reason: 불가능한 경우 사유 (거리/시간/중복)
    - distance_meters: 장소와의 거리 (미터)
    - expected_spin_rewards: 체크인 시 예상 룰렛 기회
    """
    # 서버 시간 사용 (한국 시간 기준)
    check_time = datetime.utcnow()
    
    # 장소 조회
    place_result = await db.execute(
        select(Place).where(Place.id == placeId)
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
    
    # 사용자의 해당 장소 스케줄 조회
    schedules_result = await db.execute(
        select(Schedule).where(
            and_(
                Schedule.place_id == placeId,
                Schedule.user_id == current_user.id
            )
        )
    )
    schedules = schedules_result.scalars().all()
    
    # 오늘 이미 체크인했는지 확인
    local_date = get_local_date(check_time, place.timezone)
    existing_checkin = await db.execute(
        select(Checkin).where(
            and_(
                Checkin.user_id == current_user.id,
                Checkin.place_id == placeId,
                Checkin.local_date == local_date
            )
        )
    )
    
    if existing_checkin.scalar_one_or_none():
        return CheckinEligibility(
            eligible=False,
            reason=CheckinEligibilityReason.ALREADY_CHECKED_IN,
            distance_meters=None,
            next_eligible_time=None
        )
    
    # 위치/시간 자격 확인
    eligible, reason, distance, next_time, spin_rewards = check_schedule_eligibility(
        lat, lng, check_time, place, schedules
    )
    
    return CheckinEligibility(
        eligible=eligible,
        reason=CheckinEligibilityReason(reason),
        distance_meters=distance,
        next_eligible_time=next_time,
        expected_spin_rewards=spin_rewards
    )


@router.post("", response_model=CheckinResponse, status_code=status.HTTP_201_CREATED)
async def create_checkin(
    request: Request,
    checkin_data: CheckinRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key", description="멱등성 키 (중복 방지용)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """체크인 수행 (멱등성 보장)
    
    사용자의 현재 위치에서 체크인을 수행합니다.
    서버 시간(한국 시간 기준)으로 자동 체크인 처리됩니다.
    
    **체크인 가능 시간**: 도착 예정시간 30분 전 ~ 30분 후 (총 60분)
    
    **룰렛 기회 지급**:
    - **정시 도착** (도착 예정시간 이전): 🎰 **2회** + "정시 도착 보너스" 메시지
    - **지각 도착** (도착 예정시간 이후): 🎰 **1회**
    - **중복 체크인**: 🎰 **0회** (이미 지급 완료)
    
    **중복 체크인 처리**:
    - 같은 날 같은 장소에 이미 체크인한 경우에도 **201 응답**
    - `already_completed: true`로 중복 체크인임을 표시
    - `spin_rewards: 0` (이미 룰렛 기회 지급 완료)
    - 기존 체크인 정보 반환
    
    **멱등성**: Idempotency-Key 헤더로 중복 요청 방지
    
    **Requirements**:
    - **Authorization 헤더**: `Bearer {access_token}` 필수
    - **Idempotency-Key 헤더**: 중복 방지용 고유 키 필수 (예: `checkin-123456`)
    - 장소 반경 내 위치
    - 체크인 가능 시간 내 (서버 시간 기준)
    
    **Swagger UI에서 테스트하는 방법**:
    1. 🔒 Authorize 버튼 클릭 → Bearer 토큰 입력
    2. Try it out 클릭
    3. Parameters에서 Idempotency-Key 헤더 입력 (예: `test-123`)
    4. Request body 입력 후 Execute
    
    **Returns**:
    - 체크인 정보 (ID, 위치, 거리 등)
    - spin_rewards: 획득한 룰렛 기회 수 (신규: 1-2회, 중복: 0회)
    - already_completed: 중복 체크인 여부 (true/false)
    """
    # idempotency_key는 이미 파라미터로 받아서 검증됨
    
    async def perform_checkin():
        # 서버 시간 사용 (한국 시간 기준)
        check_time = datetime.utcnow()
        
        # 장소 및 스케줄 조회
        place_result = await db.execute(
            select(Place).where(Place.id == checkin_data.place_id)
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
        
        schedules_result = await db.execute(
            select(Schedule).where(
                and_(
                    Schedule.place_id == checkin_data.place_id,
                    Schedule.user_id == current_user.id
                )
            )
        )
        schedules = schedules_result.scalars().all()
        
        # 자격 확인
        eligible, reason, distance, _, spin_rewards = check_schedule_eligibility(
            checkin_data.latitude, checkin_data.longitude, check_time, place, schedules
        )
        
        if not eligible:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": f"CHECKIN_NOT_ELIGIBLE_{reason}",
                        "message": f"체크인할 수 없습니다: {reason}"
                    }
                }
            )
        
        # 중복 체크인 확인
        local_date = get_local_date(check_time, place.timezone)
        existing_checkin_result = await db.execute(
            select(Checkin).where(
                and_(
                    Checkin.user_id == current_user.id,
                    Checkin.place_id == checkin_data.place_id,
                    Checkin.local_date == local_date
                )
            )
        )
        existing_checkin = existing_checkin_result.scalar_one_or_none()
        
        if existing_checkin:
            # 이미 체크인한 경우 기존 체크인 정보 반환 (already_completed: true)
            checkin_dict = {
                "id": existing_checkin.id,
                "user_id": existing_checkin.user_id,
                "place_id": existing_checkin.place_id,
                "latitude": existing_checkin.latitude,
                "longitude": existing_checkin.longitude,
                "distance_meters": existing_checkin.distance_meters,
                "created_at": existing_checkin.created_at,
                "spin_rewards": 0,  # 이미 지급된 상태이므로 0
                "already_completed": True
            }
            return CheckinResponse(**checkin_dict)
        
        # 체크인 생성
        new_checkin = Checkin(
            user_id=current_user.id,
            place_id=checkin_data.place_id,
            latitude=checkin_data.latitude,
            longitude=checkin_data.longitude,
            distance_meters=distance,
            local_date=local_date
        )
        
        db.add(new_checkin)
        await db.commit()
        await db.refresh(new_checkin)
        
        # 스핀 적립 (도착 시간에 따라 차등 지급)
        spin_amount = spin_rewards if spin_rewards else 1
        spin_reason = f"{place.address} 체크인"
        if spin_amount == 2:
            spin_reason += " (정시 도착 보너스)"
        
        await SpinsService.add_spins(
            db, 
            current_user.id, 
            spin_amount, 
            spin_reason
        )
        
        # 응답 객체 생성 (룰렛 기회 정보 포함)
        checkin_dict = {
            "id": new_checkin.id,
            "user_id": new_checkin.user_id,
            "place_id": new_checkin.place_id,
            "latitude": new_checkin.latitude,
            "longitude": new_checkin.longitude,
            "distance_meters": new_checkin.distance_meters,
            "created_at": new_checkin.created_at,
            "spin_rewards": spin_amount,
            "already_completed": False
        }
        
        return CheckinResponse(**checkin_dict)
    
    # 멱등성 처리
    result, response_status = await handle_idempotent_operation(
        idempotency_key, 
        perform_checkin
    )
    
    # 응답 상태 코드에 따라 처리
    if response_status == status.HTTP_409_CONFLICT:
        # 이미 처리된 요청 - 기존 결과 반환
        return result
    else:
        # 새로 처리된 요청
        return result