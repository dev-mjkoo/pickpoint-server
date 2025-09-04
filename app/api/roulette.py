import random
from fastapi import APIRouter, Depends, HTTPException, status, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user, get_idempotency_key
from app.models.user import User
from app.models.roulette import RouletteResult as RouletteResultModel
from app.schemas.roulette import RouletteResult
from app.services.spins import SpinsService
from app.core.idempotency import handle_idempotent_operation

router = APIRouter()

# MVP용 룰렛 결과 목록 (실제로는 더 정교한 로직 필요)
ROULETTE_RESULTS = [
    "축하합니다! 커피 쿠폰에 당첨되었습니다!",
    "아쉽지만 꽝입니다. 다음 기회에!",
    "축하합니다! 10% 할인 쿠폰을 받았습니다!",
    "축하합니다! 무료 음료 1잔을 받았습니다!",
    "아쉽지만 꽝입니다. 다음 기회에!",
    "축하합니다! 포인트 100점을 받았습니다!",
    "아쉽지만 꽝입니다. 다음 기회에!",
    "축하합니다! 케이크 무료 시식권을 받았습니다!",
]


@router.post("/spin", response_model=RouletteResult, status_code=status.HTTP_201_CREATED)
async def spin_roulette(
    request: Request,
    idempotency_key: str = Header(..., alias="Idempotency-Key", description="멱등성 키 (중복 방지용)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """룰렛 실행 (멱등성 보장)
    
    **Requirements**:
    - **Authorization 헤더**: `Bearer {access_token}` 필수
    - **Idempotency-Key 헤더**: 중복 방지용 고유 키 필수 (예: `spin-123456`)
    - 스핀 잔액 1개 이상 필요
    
    **Swagger UI에서 테스트하는 방법**:
    1. 🔒 Authorize 버튼 클릭 → Bearer 토큰 입력
    2. Try it out 클릭
    3. Parameters에서 Idempotency-Key 헤더 입력 (예: `spin-test-123`)
    4. Execute 클릭
    
    **Returns**:
    - 룰렛 결과 정보 (랜덤 보상)
    - 소모된 스핀 개수 (1개)
    """
    
    async def perform_spin():
        # 스핀 잔액 확인 및 차감
        success, balance_after = await SpinsService.consume_spins(
            db, current_user.id, 1, "룰렛 실행"
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": {
                        "code": "INSUFFICIENT_SPINS",
                        "message": f"스핀이 부족합니다. 현재 잔액: {balance_after}"
                    }
                }
            )
        
        # 룰렛 결과 생성 (랜덤)
        result_text = random.choice(ROULETTE_RESULTS)
        
        # 결과 저장
        roulette_result = RouletteResultModel(
            user_id=current_user.id,
            result=result_text,
            spins_consumed=1
        )
        
        db.add(roulette_result)
        await db.commit()
        await db.refresh(roulette_result)
        
        return roulette_result
    
    # 멱등성 처리
    result, response_status = await handle_idempotent_operation(
        idempotency_key,
        perform_spin
    )
    
    # 응답 상태 코드에 따라 처리
    if response_status == status.HTTP_409_CONFLICT:
        # 이미 처리된 요청 - 기존 결과 반환
        return result
    else:
        # 새로 처리된 요청
        return result