from sqlalchemy import Column, Integer, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class ProductLLMMapping(Base):
    __tablename__ = "product_llm_mappings"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    llm_config_id = Column(Integer, ForeignKey("llm_configs.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    product = relationship("Product", back_populates="mappings")
    llm_config = relationship("LLMConfig", back_populates="mappings")

    # Ensure a product can only be mapped to one LLM at a time
    __table_args__ = (
        UniqueConstraint('product_id', name='uq_product_llm_mapping'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "llm_config_id": self.llm_config_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }