from typing import List, Tuple, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from app.models.user import User
from app.models.spins import SpinsLedger, SpinType
from app.schemas.spins import SpinsLedgerEntry
from datetime import datetime
import uuid


class SpinsService:
    """스핀 관련 비즈니스 로직"""
    
    @staticmethod
    async def get_user_balance(db: AsyncSession, user_id: uuid.UUID) -> int:
        """사용자의 현재 스핀 잔액 조회"""
        result = await db.execute(
            select(User.spins_balance).where(User.id == user_id)
        )
        balance = result.scalar_one_or_none()
        return balance or 0
    
    @staticmethod
    async def add_spins(
        db: AsyncSession, 
        user_id: uuid.UUID, 
        amount: int, 
        description: str = None
    ) -> int:
        """스핀 추가 (체크인 등으로 획득)
        
        Returns:
            변경 후 잔액
        """
        # 1. 사용자 잔액 업데이트
        user_result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = user_result.scalar_one()
        
        new_balance = user.spins_balance + amount
        user.spins_balance = new_balance
        
        # 2. 내역 기록
        ledger_entry = SpinsLedger(
            user_id=user_id,
            type=SpinType.EARN,
            amount=amount,
            balance_after=new_balance,
            description=description or f"스핀 {amount}개 획득"
        )
        db.add(ledger_entry)
        
        await db.commit()
        return new_balance
    
    @staticmethod
    async def consume_spins(
        db: AsyncSession, 
        user_id: uuid.UUID, 
        amount: int = 1, 
        description: str = None
    ) -> Tuple[bool, int]:
        """스핀 소모 (룰렛 실행 등)
        
        Returns:
            (success: bool, balance_after: int)
        """
        # 1. 현재 잔액 확인
        user_result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = user_result.scalar_one()
        
        if user.spins_balance < amount:
            return False, user.spins_balance
        
        # 2. 잔액 차감
        new_balance = user.spins_balance - amount
        user.spins_balance = new_balance
        
        # 3. 내역 기록
        ledger_entry = SpinsLedger(
            user_id=user_id,
            type=SpinType.SPEND,
            amount=-amount,  # 음수로 기록
            balance_after=new_balance,
            description=description or f"룰렛 실행 (스핀 {amount}개 소모)"
        )
        db.add(ledger_entry)
        
        await db.commit()
        return True, new_balance
    
    @staticmethod
    async def get_ledger(
        db: AsyncSession,
        user_id: uuid.UUID,
        cursor: Optional[str] = None,
        limit: int = 20
    ) -> Tuple[List[SpinsLedger], bool, Optional[str]]:
        """스핀 내역 조회 (커서 기반 페이지네이션)
        
        Returns:
            (entries: List[SpinsLedger], has_more: bool, next_cursor: Optional[str])
        """
        query = select(SpinsLedger).where(SpinsLedger.user_id == user_id)
        
        # 커서 기반 페이지네이션
        if cursor:
            try:
                cursor_dt = datetime.fromisoformat(cursor)
                query = query.where(SpinsLedger.created_at < cursor_dt)
            except (ValueError, TypeError):
                pass  # 잘못된 커서는 무시
        
        # 최신순 정렬, limit+1로 조회해서 has_more 판단
        query = query.order_by(desc(SpinsLedger.created_at)).limit(limit + 1)
        
        result = await db.execute(query)
        entries = result.scalars().all()
        
        has_more = len(entries) > limit
        if has_more:
            entries = entries[:limit]
        
        next_cursor = None
        if has_more and entries:
            next_cursor = entries[-1].created_at.isoformat()
        
        return entries, has_more, next_cursor