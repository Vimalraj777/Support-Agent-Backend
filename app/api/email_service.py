# app/api/email_monitoring.py
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.database import get_db
from app.models.mapping import ProductLLMMapping
from app.models.email import MonitoredEmail, EmailCategorization
from app.schemas import (
    MonitoredEmailResponse,
    EmailFetchRequest,
    EmailCategorizeRequest,
    EmailCategorizationResponse
)
from app.services.email_service import EmailMonitoringService
from app.auth import get_current_active_user

router = APIRouter(prefix="/email-monitoring", tags=["Email Monitoring"])

@router.get("/mappings", response_model=List[dict])
async def get_mappings_for_dropdown(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get all mappings for dropdown selection"""
    result = await db.execute(
        select(
            ProductLLMMapping.id,
            ProductLLMMapping.product_id,
            ProductLLMMapping.llm_config_id
        )
    )
    mappings = result.all()
    
    # You might want to join with product and llm_config to get names
    return [
        {
            "id": m.id,
            "product_id": m.product_id,
            "llm_config_id": m.llm_config_id,
            "display_name": f"Product {m.product_id} - LLM {m.llm_config_id}"
        }
        for m in mappings
    ]

@router.post("/fetch", response_model=List[MonitoredEmailResponse])
async def fetch_emails(
    request: EmailFetchRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Fetch emails for a specific mapping"""
    service = EmailMonitoringService(db)
    emails = await service.fetch_emails(request.mapping_id, request.limit)
    
    # Optionally auto-categorize in background
    if emails:
        email_ids = [e.id for e in emails]
        background_tasks.add_task(
            auto_categorize_emails,
            email_ids,
            request.mapping_id
        )
    
    return emails

@router.post("/categorize", response_model=List[EmailCategorizationResponse])
async def categorize_emails(
    request: EmailCategorizeRequest,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Categorize emails"""
    service = EmailMonitoringService(db)
    categorizations = await service.categorize_emails(
        email_ids=request.email_ids,
        mapping_id=request.mapping_id
    )
    
    # Convert to response format
    result = []
    for cat in categorizations:
        await db.refresh(cat, ["category", "email"])
        result.append({
            "id": cat.id,
            "email_id": cat.email_id,
            "category_name": cat.category.name,
            "subcategory": cat.subcategory,
            "priority": cat.priority,
            "confidence": cat.confidence,
            "summary": cat.summary,
            "tags": cat.tags,
            "categorized_at": cat.categorized_at
        })
    
    return result

@router.get("/emails/{mapping_id}", response_model=List[MonitoredEmailResponse])
async def get_emails_by_mapping(
    mapping_id: int,
    include_processed: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get all emails for a specific mapping"""
    service = EmailMonitoringService(db)
    emails = await service.get_emails_by_mapping(mapping_id, include_processed)
    return emails

@router.get("/categories", response_model=List[dict])
async def get_categories(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get all available categories"""
    from app.models.email import EmailCategory
    result = await db.execute(select(EmailCategory))
    categories = result.scalars().all()
    
    return [
        {
            "id": c.id,
            "name": c.name,
            "description": c.description,
            "parent_id": c.parent_id
        }
        for c in categories
    ]

async def auto_categorize_emails(email_ids: List[int], mapping_id: int):
    """Background task to auto-categorize emails"""
    # This would run in the background
    # You'd need to create a new db session here
    pass