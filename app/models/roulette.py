from sqlalchemy import Column, String, Integer, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db import Base, UUIDMixin, TimestampMixin


class RouletteResult(Base, UUIDMixin, TimestampMixin):
    """룰렛 결과 모델"""
    __tablename__ = "roulette_results"
    
    # 외래키
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # 룰렛 결과
    result = Column(Text, nullable=False)  # 예: "축하합니다! 커피 쿠폰에 당첨되었습니다."
    
    # 소모된 스핀 수
    spins_consumed = Column(Integer, default=1, nullable=False)
    
    # 관계 설정 (문자열로 정의)
    user = relationship("User", back_populates="roulette_results", lazy="select")
    
    def __repr__(self):
        return f"<RouletteResult(id={self.id}, user_id={self.user_id}, result={self.result[:50]})>"