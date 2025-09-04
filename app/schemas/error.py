from pydantic import BaseModel
from typing import Optional, Any


class ErrorDetail(BaseModel):
    """에러 상세 정보"""
    code: str
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    """통일된 에러 응답 형식"""
    error: ErrorDetail