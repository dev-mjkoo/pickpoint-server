from typing import Dict, Any, Optional
from fastapi import HTTPException, status
import time
import threading
from datetime import datetime, timedelta

# 간단한 in-memory idempotency 저장소 (실제 운영에서는 Redis 등 사용)
class IdempotencyStore:
    def __init__(self):
        self._store: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._cleanup_threshold = 1000  # 정리 임계값
        
    def store_result(self, key: str, result: Any, ttl_seconds: int = 3600):
        """결과 저장"""
        with self._lock:
            self._store[key] = {
                "result": result,
                "created_at": datetime.utcnow(),
                "expires_at": datetime.utcnow() + timedelta(seconds=ttl_seconds)
            }
            
            # 주기적으로 만료된 항목 정리
            if len(self._store) > self._cleanup_threshold:
                self._cleanup_expired()
    
    def get_result(self, key: str) -> Optional[Any]:
        """저장된 결과 조회"""
        with self._lock:
            if key not in self._store:
                return None
                
            entry = self._store[key]
            if datetime.utcnow() > entry["expires_at"]:
                del self._store[key]
                return None
                
            return entry["result"]
    
    def _cleanup_expired(self):
        """만료된 항목 정리 (내부 메서드)"""
        now = datetime.utcnow()
        expired_keys = [
            key for key, entry in self._store.items()
            if now > entry["expires_at"]
        ]
        for key in expired_keys:
            del self._store[key]


# 전역 idempotency 저장소
idempotency_store = IdempotencyStore()


def get_idempotency_key_from_request(request) -> Optional[str]:
    """요청에서 Idempotency-Key 헤더 추출"""
    return request.headers.get("idempotency-key")


async def handle_idempotent_operation(idempotency_key: str, operation_func, *args, **kwargs):
    """멱등 작업 처리
    
    Args:
        idempotency_key: 멱등성 키
        operation_func: 실행할 비동기 함수
        *args, **kwargs: 함수 인자들
    
    Returns:
        작업 결과 (새로 실행되거나 이전 결과)
    """
    if not idempotency_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": {
                    "code": "MISSING_IDEMPOTENCY_KEY",
                    "message": "Idempotency-Key 헤더가 필요합니다"
                }
            }
        )
    
    # 이미 처리된 요청인지 확인
    existing_result = idempotency_store.get_result(idempotency_key)
    if existing_result is not None:
        # 409 Conflict로 기존 결과 반환 (멱등성 보장)
        return existing_result, status.HTTP_409_CONFLICT
    
    # 새로운 요청 처리
    try:
        result = await operation_func(*args, **kwargs)
        idempotency_store.store_result(idempotency_key, result)
        return result, status.HTTP_201_CREATED
    except Exception as e:
        # 실패한 요청은 저장하지 않음 (재시도 가능)
        raise e


def create_operation_key(user_id: str, operation: str, **params) -> str:
    """작업별 고유 키 생성
    
    Args:
        user_id: 사용자 ID
        operation: 작업 타입 (예: "checkin", "spin")
        **params: 추가 매개변수 (place_id 등)
    
    Returns:
        고유 키 문자열
    """
    param_str = "_".join(f"{k}:{v}" for k, v in sorted(params.items()))
    return f"{user_id}:{operation}:{param_str}"