from sqlalchemy import Column, String, Integer, Text, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import enum
from app.db import Base, UUIDMixin, TimestampMixin


class SpinType(str, enum.Enum):
    """스핀 타입"""
    EARN = "EARN"    # 획득 (체크인 등)
    SPEND = "SPEND"  # 사용 (룰렛 실행)


class SpinsLedger(Base, UUIDMixin, TimestampMixin):
    """스핀 획득/사용 내역 모델"""
    __tablename__ = "spins_ledger"
    
    # 외래키
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # 스핀 타입 (EARN/SPEND)
    type = Column(Enum(SpinType), nullable=False)
    
    # 변경량 (양수: 획득, 음수: 사용)
    amount = Column(Integer, nullable=False)
    
    # 변경 후 잔액
    balance_after = Column(Integer, nullable=False)
    
    # 설명
    description = Column(Text, nullable=True)
    
    # 관계 설정 (문자열로 정의)
    user = relationship("User", back_populates="spins_ledger", lazy="select")
    
    def __repr__(self):
        return f"<SpinsLedger(id={self.id}, user_id={self.user_id}, type={self.type}, amount={self.amount})>"