from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List
from datetime import datetime

# Product Schemas
class ProductBase(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=255)
    product_id: str = Field(..., min_length=1, max_length=100)
    support_emails: List[EmailStr]
    description: Optional[str] = None
    company_name: Optional[str] = None
    version: str = "1.0.0"

class ProductCreate(ProductBase):
    pass

class ProductUpdate(ProductBase):
    pass

class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

# LLM Config Schemas
class LLMConfigBase(BaseModel):
    llm_name: str = Field(..., min_length=1, max_length=255)
    llm_type: str = Field(..., min_length=1, max_length=100)
    api_key: str = Field(..., min_length=1)
    base_url: Optional[str] = None
    is_active: bool = True
    max_tokens: int = Field(default=4096, ge=1, le=128000)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)

class LLMConfigCreate(LLMConfigBase):
    pass

class LLMConfigUpdate(LLMConfigBase):
    pass

class LLMConfigResponse(BaseModel):
    id: int
    llm_name: str
    llm_type: str
    base_url: Optional[str]
    is_active: bool
    max_tokens: int
    temperature: float
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class LLMConfigDetailResponse(LLMConfigResponse):
    api_key: str

    class Config:
        from_attributes = True

# Mapping Schemas
class MappingCreate(BaseModel):
    product_id: int
    llm_config_id: int

class MappingResponse(BaseModel):
    id: int
    product_id: int
    llm_config_id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Dashboard Schemas
class DashboardStats(BaseModel):
    total_products: int
    active_llms: int
    mapped_products: int
    inactive_llms: int
    total_mappings: int
    
    
class EmailCategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None

class EmailCategoryCreate(EmailCategoryBase):
    pass

class EmailCategoryResponse(EmailCategoryBase):
    id: int
    class Config:
        from_attributes = True

class MonitoredEmailBase(BaseModel):
    subject: str
    sender: str
    received_date: datetime
    body: str

class MonitoredEmailCreate(MonitoredEmailBase):
    mapping_id: int
    email_message_id: str

class CategorizationResult(BaseModel):
    category: str
    subcategory: Optional[str] = None
    priority: str = Field(..., pattern="^(low|medium|high|urgent)$")
    confidence: float = Field(..., ge=0, le=1)
    summary: str
    tags: List[str] = []

class EmailCategorizationResponse(BaseModel):
    id: int
    email_id: int
    category_name: str
    subcategory: Optional[str]
    priority: str
    confidence: float
    summary: str
    tags: List[str]
    categorized_at: datetime
    
    class Config:
        from_attributes = True

class MonitoredEmailResponse(BaseModel):
    id: int
    mapping_id: int
    subject: str
    sender: str
    received_date: datetime
    is_processed: bool
    fetched_at: datetime
    processed_at: Optional[datetime]
    categorization: Optional[EmailCategorizationResponse]
    
    class Config:
        from_attributes = True

class EmailFetchRequest(BaseModel):
    mapping_id: int
    limit: Optional[int] = 10

class EmailCategorizeRequest(BaseModel):
    email_ids: Optional[List[int]] = None  # If None, process all unprocessed
    mapping_id: Optional[int] = None  # If provided, only process emails for this mapping