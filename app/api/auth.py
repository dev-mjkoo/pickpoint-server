from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_db
from app.core.security import verify_password, get_password_hash, create_token_pair
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, AuthTokens

router = APIRouter()


@router.post("/signup", response_model=AuthTokens, status_code=status.HTTP_201_CREATED)
async def signup(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """사용자 회원가입"""
    # 이메일 중복 확인
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "EMAIL_ALREADY_EXISTS",
                    "message": "이미 존재하는 이메일입니다"
                }
            }
        )
    
    # 새 사용자 생성
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        name=user_data.name,
        hashed_password=hashed_password,
        is_active=True,
        spins_balance=0
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    # JWT 토큰 생성
    tokens = create_token_pair(str(new_user.id))
    return tokens


@router.post("/login", response_model=AuthTokens)
async def login(
    user_data: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """사용자 로그인"""
    # 사용자 조회
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    user = result.scalar_one_or_none()
    
    # 사용자 존재 여부 및 비밀번호 확인
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": "이메일 또는 비밀번호가 잘못되었습니다"
                }
            }
        )
    
    # 계정 활성화 상태 확인
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "INACTIVE_USER",
                    "message": "비활성화된 계정입니다"
                }
            }
        )
    
    # JWT 토큰 생성
    tokens = create_token_pair(str(user.id))
    return tokens