from sqlalchemy import Column, Float, ForeignKey, Date, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db import Base, UUIDMixin, TimestampMixin


class Checkin(Base, UUIDMixin, TimestampMixin):
    """체크인 기록 모델"""
    __tablename__ = "checkins"
    
    # 외래키
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    place_id = Column(UUID(as_uuid=True), ForeignKey("places.id"), nullable=False)
    
    # 체크인 시점의 위치 정보
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    distance_meters = Column(Float, nullable=False)  # 장소로부터의 거리
    
    # 체크인 날짜 (로컬 날짜 기준, 하루 1회 제한용)
    local_date = Column(Date, nullable=False)
    
    # 관계 설정 (문자열로 정의)
    user = relationship("User", back_populates="checkins", lazy="select")
    place = relationship("Place", back_populates="checkins", lazy="select")
    
    # 제약 조건: 사용자별 장소별 하루 1회만 체크인 가능
    __table_args__ = (
        UniqueConstraint('user_id', 'place_id', 'local_date', name='uq_user_place_date'),
        Index('ix_checkins_user_place_date', 'user_id', 'place_id', 'local_date'),
    )
    
    def __repr__(self):
        return f"<Checkin(id={self.id}, user_id={self.user_id}, place_id={self.place_id}, date={self.local_date})>"