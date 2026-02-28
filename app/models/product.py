from sqlalchemy import Column, Integer, String, Text, DateTime, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    product_name = Column(String(255), nullable=False)
    product_id = Column(String(100), unique=True, nullable=False, index=True)
    support_emails = Column(ARRAY(String), nullable=False)
    description = Column(Text, nullable=True)
    company_name = Column(String(255), nullable=True)
    version = Column(String(50), default="1.0.0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    mappings = relationship("ProductLLMMapping", back_populates="product", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "product_name": self.product_name,
            "product_id": self.product_id,
            "support_emails": self.support_emails,
            "description": self.description,
            "company_name": self.company_name,
            "version": self.version,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }