from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from typing import List

from app.database import get_db
from app.models.mapping import ProductLLMMapping
from app.models.product import Product
from app.models.llm_config import LLMConfig
from app.schemas import MappingCreate, MappingResponse
from app.auth import get_current_active_user

router = APIRouter()

@router.get("/", response_model=List[MappingResponse])
async def get_mappings(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get all product-LLM mappings"""
    result = await db.execute(select(ProductLLMMapping))
    mappings = result.scalars().all()
    return mappings

@router.get("/{mapping_id}", response_model=MappingResponse)
async def get_mapping(
    mapping_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get a specific mapping by ID"""
    result = await db.execute(
        select(ProductLLMMapping).where(ProductLLMMapping.id == mapping_id)
    )
    mapping = result.scalar_one_or_none()
    
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mapping with id {mapping_id} not found"
        )
    
    return mapping

@router.get("/product/{product_id}", response_model=MappingResponse)
async def get_mapping_by_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get mapping for a specific product"""
    result = await db.execute(
        select(ProductLLMMapping).where(ProductLLMMapping.product_id == product_id)
    )
    mapping = result.scalar_one_or_none()
    
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No mapping found for product id {product_id}"
        )
    
    return mapping

@router.post("/", response_model=MappingResponse, status_code=status.HTTP_201_CREATED)
async def create_mapping(
    mapping_data: MappingCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Create a new product-LLM mapping"""
    
    # Verify product exists
    product_result = await db.execute(
        select(Product).where(Product.id == mapping_data.product_id)
    )
    product = product_result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {mapping_data.product_id} not found"
        )
    
    # Verify LLM config exists and is active
    llm_result = await db.execute(
        select(LLMConfig).where(LLMConfig.id == mapping_data.llm_config_id)
    )
    llm_config = llm_result.scalar_one_or_none()
    
    if not llm_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM Config with id {mapping_data.llm_config_id} not found"
        )
    
    if not llm_config.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot map to an inactive LLM configuration"
        )
    
    # Check if product is already mapped
    existing_mapping = await db.execute(
        select(ProductLLMMapping).where(ProductLLMMapping.product_id == mapping_data.product_id)
    )
    if existing_mapping.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product '{product.product_name}' is already mapped to an LLM. Remove the existing mapping first."
        )
    
    try:
        mapping = ProductLLMMapping(
            product_id=mapping_data.product_id,
            llm_config_id=mapping_data.llm_config_id
        )
        
        db.add(mapping)
        await db.commit()
        await db.refresh(mapping)
        
        return mapping
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to create mapping due to database constraint"
        )

@router.delete("/{mapping_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mapping(
    mapping_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Delete a product-LLM mapping"""
    result = await db.execute(
        select(ProductLLMMapping).where(ProductLLMMapping.id == mapping_id)
    )
    mapping = result.scalar_one_or_none()
    
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mapping with id {mapping_id} not found"
        )
    
    await db.delete(mapping)
    await db.commit()
    
    return None

@router.put("/{mapping_id}", response_model=MappingResponse)
async def update_mapping(
    mapping_id: int,
    mapping_data: MappingCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update a product-LLM mapping"""
    result = await db.execute(
        select(ProductLLMMapping).where(ProductLLMMapping.id == mapping_id)
    )
    mapping = result.scalar_one_or_none()
    
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mapping with id {mapping_id} not found"
        )
    
    # Verify new LLM config exists and is active
    llm_result = await db.execute(
        select(LLMConfig).where(LLMConfig.id == mapping_data.llm_config_id)
    )
    llm_config = llm_result.scalar_one_or_none()
    
    if not llm_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"LLM Config with id {mapping_data.llm_config_id} not found"
        )
    
    if not llm_config.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot map to an inactive LLM configuration"
        )
    
    mapping.llm_config_id = mapping_data.llm_config_id
    
    await db.commit()
    await db.refresh(mapping)
    
    return mapping