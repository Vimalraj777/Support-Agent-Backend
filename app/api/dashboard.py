from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.product import Product
from app.models.llm_config import LLMConfig
from app.models.mapping import ProductLLMMapping
from app.schemas import DashboardStats
from app.auth import get_current_active_user

router = APIRouter()

@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get dashboard statistics"""
    
    # Total products
    total_products_result = await db.execute(select(func.count(Product.id)))
    total_products = total_products_result.scalar()
    
    # Active LLMs
    active_llms_result = await db.execute(
        select(func.count(LLMConfig.id)).where(LLMConfig.is_active == True)
    )
    active_llms = active_llms_result.scalar()
    
    # Inactive LLMs
    inactive_llms_result = await db.execute(
        select(func.count(LLMConfig.id)).where(LLMConfig.is_active == False)
    )
    inactive_llms = inactive_llms_result.scalar()
    
    # Total mappings
    total_mappings_result = await db.execute(select(func.count(ProductLLMMapping.id)))
    total_mappings = total_mappings_result.scalar()
    
    # Mapped products (products that have a mapping)
    mapped_products_result = await db.execute(
        select(func.count(func.distinct(ProductLLMMapping.product_id)))
    )
    mapped_products = mapped_products_result.scalar()
    
    return DashboardStats(
        total_products=total_products or 0,
        active_llms=active_llms or 0,
        inactive_llms=inactive_llms or 0,
        mapped_products=mapped_products or 0,
        total_mappings=total_mappings or 0
    )

@router.get("/recent-activities")
async def get_recent_activities(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get recent activities (placeholder for future implementation)"""
    # This would typically fetch from an activity log table
    # For now, returning sample data structure
    return {
        "activities": [
            {
                "id": 1,
                "type": "product_created",
                "message": "New product registered: Example Product",
                "timestamp": "2024-02-14T10:30:00Z"
            },
            {
                "id": 2,
                "type": "llm_configured",
                "message": "LLM configured: Gemini 2.5 Flash",
                "timestamp": "2024-02-14T09:15:00Z"
            }
        ]
    }

@router.get("/system-status")
async def get_system_status(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get system status information"""
    # This would check various system components
    # For now, returning sample status data
    return {
        "services": [
            {
                "name": "Database",
                "status": "healthy",
                "last_check": "2024-02-14T12:00:00Z"
            },
            {
                "name": "Email Monitor",
                "status": "running",
                "last_check": "2024-02-14T12:00:00Z"
            },
            {
                "name": "LLM Service",
                "status": "active",
                "last_check": "2024-02-14T12:00:00Z"
            }
        ]
    }