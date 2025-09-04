from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.spins import SpinsBalance, SpinsLedger
from app.services.spins import SpinsService

router = APIRouter()


@router.get("/balance", response_model=SpinsBalance)
async def get_spins_balance(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """사용자의 현재 스핀 잔액 조회"""
    balance = await SpinsService.get_user_balance(db, current_user.id)
    return SpinsBalance(balance=balance)


@router.get("/ledger", response_model=SpinsLedger)
async def get_spins_ledger(
    cursor: Optional[str] = Query(None, description="페이지네이션 커서"),
    limit: int = Query(20, ge=1, le=100, description="조회할 항목 수"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """스핀 획득/사용 내역 조회"""
    entries, has_more, next_cursor = await SpinsService.get_ledger(
        db, current_user.id, cursor, limit
    )
    
    return SpinsLedger(
        entries=entries,
        has_more=has_more,
        next_cursor=next_cursor
    )