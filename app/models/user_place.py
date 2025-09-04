from sqlalchemy import Column, String, Text, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from app.db import Base, UUIDMixin, TimestampMixin


class UserPlace(Base, UUIDMixin, TimestampMixin):
    """사용자별 등록된 장소 모델"""
    __tablename__ = "user_places"
    
    # 외래키
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    place_id = Column(UUID(as_uuid=True), ForeignKey("places.id"), nullable=False)
    
    # 사용자별 개인화 정보
    name = Column(String(255), nullable=False)  # 사용자가 지은 장소 이름
    description = Column(Text, nullable=True)   # 사용자가 작성한 설명
    
    # 관계 설정 (문자열로 정의)
    user = relationship("User", back_populates="user_places", lazy="select")
    place = relationship("Place", back_populates="user_places", lazy="select")
    
    # 제약 조건: 사용자별 같은 장소 중복 등록 방지
    __table_args__ = (
        UniqueConstraint('user_id', 'place_id', name='uq_user_place'),
        Index('ix_user_places_user_id', 'user_id'),
    )
    
    def __repr__(self):
        return f"<UserPlace(id={self.id}, user_id={self.user_id}, place_id={self.place_id})>"