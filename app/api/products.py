from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from typing import List

from app.database import get_db
from app.models.product import Product
from app.models.mapping import ProductLLMMapping
from app.schemas import ProductCreate, ProductUpdate, ProductResponse
from app.auth import get_current_active_user

router = APIRouter()

@router.get("/", response_model=List[ProductResponse])
async def get_products(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get all products"""
    result = await db.execute(select(Product))
    products = result.scalars().all()
    return products

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Get a specific product by ID"""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )
    
    return product

@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    product_data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Create a new product"""
    try:
        product = Product(
            product_name=product_data.product_name,
            product_id=product_data.product_id,
            support_emails=product_data.support_emails,
            description=product_data.description,
            company_name=product_data.company_name,
            version=product_data.version
        )
        
        db.add(product)
        await db.commit()
        await db.refresh(product)
        
        return product
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product with product_id '{product_data.product_id}' already exists"
        )

@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Update a product"""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )
    
    try:
        product.product_name = product_data.product_name
        product.product_id = product_data.product_id
        product.support_emails = product_data.support_emails
        product.description = product_data.description
        product.company_name = product_data.company_name
        product.version = product_data.version
        
        await db.commit()
        await db.refresh(product)
        
        return product
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product with product_id '{product_data.product_id}' already exists"
        )

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_active_user)
):
    """Delete a product"""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )
    
    # Check if product is mapped to an LLM
    mapping_result = await db.execute(
        select(ProductLLMMapping).where(ProductLLMMapping.product_id == product_id)
    )
    mapping = mapping_result.scalar_one_or_none()
    
    if mapping:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete product: It is currently mapped to an LLM. Remove the mapping first."
        )
    
    await db.delete(product)
    await db.commit()
    
    return None