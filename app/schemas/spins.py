from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from enum import Enum
import uuid


class SpinType(str, Enum):
    """스핀 타입"""
    EARN = "EARN"
    SPEND = "SPEND"


class SpinsBalance(BaseModel):
    """스핀 잔액 응답"""
    balance: int


class SpinsLedgerEntry(BaseModel):
    """스핀 내역 항목"""
    id: uuid.UUID
    type: SpinType
    amount: int
    balance_after: int
    description: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class SpinsLedger(BaseModel):
    """스핀 내역 응답"""
    entries: List[SpinsLedgerEntry]
    has_more: bool
    next_cursor: Optional[str] = None