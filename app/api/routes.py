from fastapi import APIRouter
from app.api import auth, unified_schedules, checkins, spins, roulette

# 메인 API 라우터
router = APIRouter()

# 각 모듈의 라우터 포함 (클라이언트용 API만)
router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(unified_schedules.router, prefix="/schedules", tags=["schedules"])
router.include_router(checkins.router, prefix="/checkins", tags=["checkins"])
router.include_router(spins.router, prefix="/spins", tags=["spins"])
router.include_router(roulette.router, prefix="/roulette", tags=["roulette"])

@router.get("/ping", tags=["health"])
def ping():
    """API 연결 테스트"""
    return {"message": "pong"}
