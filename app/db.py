from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Float, Text
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime
from app.core.config import settings

# 비동기 데이터베이스 엔진 생성
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # SQL 로그 출력 (개발 환경에서만)
    pool_pre_ping=True,   # 연결 상태 확인
)

# 비동기 세션 팩토리
AsyncSessionLocal = async_sessionmaker(
    engine, 
    class_=AsyncSession, 
    expire_on_commit=False
)

# SQLAlchemy Base 클래스
class Base(DeclarativeBase):
    pass

# 공통 필드 믹스인
class TimestampMixin:
    """생성/수정 시간 필드"""
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

class UUIDMixin:
    """UUID 기본키 필드"""
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

# 데이터베이스 세션 의존성
async def get_db() -> AsyncSession:
    """데이터베이스 세션 의존성 함수"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()