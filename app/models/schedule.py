from sqlalchemy import Column, Date, Time, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db import Base, UUIDMixin, TimestampMixin


class Schedule(Base, UUIDMixin, TimestampMixin):
    """사용자별 장소 도착 예정 스케줄 모델"""
    __tablename__ = "schedules"
    
    # 외래키
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    place_id = Column(UUID(as_uuid=True), ForeignKey("places.id"), nullable=False)
    
    # 도착 예정 일자
    scheduled_date = Column(Date, nullable=False)
    
    # 도착 예정 시간
    arrival_time = Column(Time, nullable=False)
    
    # 관계 설정 (문자열로 정의)
    user = relationship("User", back_populates="schedules", lazy="select")
    place = relationship("Place", back_populates="schedules", lazy="select")
    
    # 제약 조건: 사용자별 같은 장소, 같은 날짜에는 하나의 스케줄만
    __table_args__ = (
        UniqueConstraint('user_id', 'place_id', 'scheduled_date', name='uq_user_place_date_schedule'),
        Index('ix_schedules_user_date', 'user_id', 'scheduled_date'),
    )
    
    def __repr__(self):
        return f"<Schedule(id={self.id}, user_id={self.user_id}, place_id={self.place_id}, date={self.scheduled_date}, time={self.arrival_time})>"