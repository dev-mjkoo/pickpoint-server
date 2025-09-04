from sqlalchemy import Column, String, Float, Integer, Text
from sqlalchemy.orm import relationship
from app.db import Base, UUIDMixin, TimestampMixin


class Place(Base, UUIDMixin, TimestampMixin):
    """장소 모델"""
    __tablename__ = "places"
    
    address = Column(String(500), nullable=False)  # 도로명 주소 (필수)
    
    # 위치 정보
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    
    # 시간대 정보
    timezone = Column(String(50), nullable=False, default="Asia/Seoul")
    
    # 관계 설정 (문자열로 정의)
    schedules = relationship("Schedule", back_populates="place", cascade="all, delete-orphan", lazy="select")
    checkins = relationship("Checkin", back_populates="place", lazy="select")
    user_places = relationship("UserPlace", back_populates="place", lazy="select")
    
    def __repr__(self):
        return f"<Place(id={self.id}, address={self.address})>"