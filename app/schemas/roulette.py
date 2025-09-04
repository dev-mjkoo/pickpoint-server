from pydantic import BaseModel
from datetime import datetime
import uuid


class RouletteResult(BaseModel):
    """룰렛 결과 응답"""
    id: uuid.UUID
    result: str
    spins_consumed: int
    created_at: datetime
    
    class Config:
        from_attributes = True