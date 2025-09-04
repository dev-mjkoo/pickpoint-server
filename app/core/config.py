from typing import Any, Dict, List, Optional, Union
from pydantic import AnyHttpUrl, EmailStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
import secrets


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_ignore_empty=True, 
        extra="ignore"
    )
    
    # API 설정
    API_V1_STR: str = "/v1"
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8  # 8 days
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 30  # 30 days
    
    # 체크인 설정
    CHECKIN_RADIUS_METERS: int = 500  # 체크인 허용 반경(미터)
    
    # CORS 설정 - 로컬 개발용
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = [
        "http://localhost:3000",
        "http://localhost:8000", 
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
        "http://localhost:5173",  # Vite 개발서버
        "http://127.0.0.1:5500",  # Live Server
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> Union[List[str], str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # 데이터베이스 설정
    DATABASE_URL: str = "postgresql+asyncpg://pickpoint:pickpoint123@localhost:5432/pickpoint"
    
    # 프로젝트 설정
    PROJECT_NAME: str = "PickPoint API"
    PROJECT_DESCRIPTION: str = "장소 기반 체크인 및 룰렛 서비스"
    VERSION: str = "1.0.0"
    
    # 환경 설정
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # 로그 설정
    LOG_LEVEL: str = "INFO"
    
    # JWT 알고리즘
    ALGORITHM: str = "HS256"
    
    # 기본 시간대
    DEFAULT_TIMEZONE: str = "Asia/Seoul"
    
    # 카카오맵 API 설정
    KAKAO_REST_API_KEY: Optional[str] = None


settings = Settings()
