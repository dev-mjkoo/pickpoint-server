from sqlalchemy import Column, String, Boolean, Integer
from sqlalchemy.orm import relationship
from app.db import Base, UUIDMixin, TimestampMixin


class User(Base, UUIDMixin, TimestampMixin):
    """사용자 모델"""
    __tablename__ = "users"
    
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # 룰렛 잔여 회수 (스핀 밸런스)
    spins_balance = Column(Integer, default=0, nullable=False)
    
    # 관계 설정 (문자열로 정의하여 순환참조 방지)
    checkins = relationship("Checkin", back_populates="user", lazy="select")
    spins_ledger = relationship("SpinsLedger", back_populates="user", lazy="select")
    roulette_results = relationship("RouletteResult", back_populates="user", lazy="select")
    user_places = relationship("UserPlace", back_populates="user", lazy="select")
    schedules = relationship("Schedule", back_populates="user", lazy="select")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"