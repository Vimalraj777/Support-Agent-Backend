# app/models/email.py
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

class MonitoredEmail(Base):
    """Emails being monitored for a product"""
    __tablename__ = "monitored_emails"

    id = Column(Integer, primary_key=True, index=True)
    mapping_id = Column(Integer, ForeignKey("product_llm_mappings.id", ondelete="CASCADE"), nullable=False)
    
    # Email data
    email_message_id = Column(String(255), unique=True, index=True)  # Original email ID from IMAP
    subject = Column(String(500))
    sender = Column(String(255))
    received_date = Column(DateTime)
    body = Column(Text)
    
    # Processing status
    is_processed = Column(Boolean, default=False)
    processing_error = Column(Text, nullable=True)
    
    # Timestamps
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    mapping = relationship("ProductLLMMapping", backref="monitored_emails")
    categorization = relationship("EmailCategorization", back_populates="email", uselist=False, cascade="all, delete-orphan")

class EmailCategory(Base):
    """Predefined categories for emails"""
    __tablename__ = "email_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    parent_id = Column(Integer, ForeignKey("email_categories.id"), nullable=True)
    
    # Relationships
    parent = relationship("EmailCategory", remote_side=[id], backref="subcategories")
    categorizations = relationship("EmailCategorization", back_populates="category")

class EmailCategorization(Base):
    """Store categorization results"""
    __tablename__ = "email_categorizations"

    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(Integer, ForeignKey("monitored_emails.id", ondelete="CASCADE"), unique=True, nullable=False)
    category_id = Column(Integer, ForeignKey("email_categories.id"), nullable=False)
    
    # Categorization results
    subcategory = Column(String(100), nullable=True)
    priority = Column(String(20), nullable=False)  # low, medium, high, urgent
    confidence = Column(Float, nullable=False)
    summary = Column(Text, nullable=False)
    tags = Column(JSON, default=list)  # Store as JSON array
    
    # LLM info
    llm_model = Column(String(100), nullable=False)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Timestamps
    categorized_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    email = relationship("MonitoredEmail", back_populates="categorization")
    category = relationship("EmailCategory", back_populates="categorizations")