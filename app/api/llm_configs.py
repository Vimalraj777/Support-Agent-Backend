from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from typing import List

from app.database import get_db
from app.models.llm_config import LLMConfig
from app.models.mapping import ProductLLMMapping
from app.schemas import LLMConfigCreate, LLMConfigUpdate, LLMConfigResponse, LLMConfigDetailResponse
from app.auth import get_current_active_user

router = APIRouter()

@router.get("/", response_model=List[LLMConfigResponse])
async def get_llm_configs(
    active_only: bool = Query(False, description="Filter only active LLMs"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get all LLM configurations"""
    query = select(LLMConfig)
    
    if active_only:
        query = query.where(LLMConfig.is_active == True)
    
    result = await db.execute(query)
    llm_configs = result.scalars().all()
    return llm_configs

@router.get("/{llm_id}", response_model=LLMConfigDetailResponse)
async def get_llm_config(
    llm_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get a specific LLM configuration by ID"""
    result = await db.execute(select(LLMConfig).where(LLMConfig.id == llm_id))
    llm_config = result.scalar_one_or_none()
    
    if not llm_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM Config with id {llm_id} not found"
        )
    
    return llm_config

@router.post("/", response_model=LLMConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_llm_config(
    llm_data: LLMConfigCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Create a new LLM configuration"""
    try:
        llm_config = LLMConfig(
            llm_name=llm_data.llm_name,
            llm_type=llm_data.llm_type,
            api_key=llm_data.api_key,
            base_url=llm_data.base_url,
            is_active=llm_data.is_active,
            max_tokens=llm_data.max_tokens,
            temperature=llm_data.temperature
        )
        
        db.add(llm_config)
        await db.commit()
        await db.refresh(llm_config)
        
        return llm_config
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"LLM Config with name '{llm_data.llm_name}' already exists"
        )

@router.put("/{llm_id}", response_model=LLMConfigResponse)
async def update_llm_config(
    llm_id: int,
    llm_data: LLMConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update an LLM configuration"""
    result = await db.execute(select(LLMConfig).where(LLMConfig.id == llm_id))
    llm_config = result.scalar_one_or_none()
    
    if not llm_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM Config with id {llm_id} not found"
        )
    
    try:
        llm_config.llm_name = llm_data.llm_name
        llm_config.llm_type = llm_data.llm_type
        llm_config.api_key = llm_data.api_key
        llm_config.base_url = llm_data.base_url
        llm_config.is_active = llm_data.is_active
        llm_config.max_tokens = llm_data.max_tokens
        llm_config.temperature = llm_data.temperature
        
        await db.commit()
        await db.refresh(llm_config)
        
        return llm_config
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"LLM Config with name '{llm_data.llm_name}' already exists"
        )

@router.delete("/{llm_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_llm_config(
    llm_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Delete an LLM configuration"""
    result = await db.execute(select(LLMConfig).where(LLMConfig.id == llm_id))
    llm_config = result.scalar_one_or_none()
    
    if not llm_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM Config with id {llm_id} not found"
        )
    
    # Check if LLM is mapped to a product
    mapping_result = await db.execute(
        select(ProductLLMMapping).where(ProductLLMMapping.llm_config_id == llm_id)
    )
    mapping = mapping_result.scalar_one_or_none()
    
    if mapping:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete LLM config: It is currently mapped to a product. Remove the mapping first."
        )
    
    await db.delete(llm_config)
    await db.commit()
    
    return None

@router.patch("/{llm_id}/toggle", response_model=LLMConfigResponse)
async def toggle_llm_config_status(
    llm_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Toggle LLM configuration active status"""
    result = await db.execute(select(LLMConfig).where(LLMConfig.id == llm_id))
    llm_config = result.scalar_one_or_none()
    
    if not llm_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM Config with id {llm_id} not found"
        )
    
    llm_config.is_active = not llm_config.is_active
    
    await db.commit()
    await db.refresh(llm_config)
    
    return llm_config