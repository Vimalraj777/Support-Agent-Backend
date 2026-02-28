from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class LLMConfig(Base):
    __tablename__ = "llm_configs"

    id = Column(Integer, primary_key=True, index=True)
    llm_name = Column(String(255), nullable=False, unique=True)
    llm_type = Column(String(100), nullable=False)
    api_key = Column(Text, nullable=False)
    base_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    max_tokens = Column(Integer, default=4096)
    temperature = Column(Float, default=0.7)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    mappings = relationship("ProductLLMMapping", back_populates="llm_config", cascade="all, delete-orphan")

    def to_dict(self, include_api_key=False):
        result = {
            "id": self.id,
            "llm_name": self.llm_name,
            "llm_type": self.llm_type,
            "base_url": self.base_url,
            "is_active": self.is_active,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
        
        if include_api_key:
            result["api_key"] = self.api_key
        
        return result