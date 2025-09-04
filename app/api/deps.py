from typing import Generator, Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from app.db import AsyncSessionLocal
from app.core.security import verify_token
from app.models.user import User
from app.schemas.error import ErrorResponse

# HTTP Bearer 토큰 스키마
security = HTTPBearer()

# 데이터베이스 세션 의존성
async def get_db() -> Generator[AsyncSession, None, None]:
    """데이터베이스 세션 의존성"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# 현재 사용자 의존성
async def get_current_user(
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    """현재 로그인된 사용자 조회"""
    # JWT 토큰 검증
    user_id = verify_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INVALID_TOKEN",
                    "message": "유효하지 않은 토큰입니다"
                }
            }
        )
    
    # 데이터베이스에서 사용자 조회
    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INVALID_USER_ID",
                    "message": "유효하지 않은 사용자 ID입니다"
                }
            }
        )
    
    result = await db.execute(select(User).where(User.id == user_uuid))
    user = result.scalar_one_or_none()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": "사용자를 찾을 수 없습니다"
                }
            }
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INACTIVE_USER",
                    "message": "비활성화된 사용자입니다"
                }
            }
        )
    
    return user


# 활성 사용자만 허용
async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """현재 활성화된 사용자만 허용"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="비활성화된 사용자입니다"
        )
    return current_user


# Idempotency-Key 추출
def get_idempotency_key(request: Request) -> Optional[str]:
    """요청 헤더에서 Idempotency-Key 추출"""
    return request.headers.get("idempotency-key")