# app/services/email_service.py
import logging
import time
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from datetime import datetime
from fastapi import HTTPException, status

from app.models.email import MonitoredEmail, EmailCategorization, EmailCategory
from app.models.mapping import ProductLLMMapping
from app.models.product import Product
from app.models.llm_config import LLMConfig
from app.services.email_reader import EmailReader
from app.services.ticket_categorizer import TicketCategorizer

logger = logging.getLogger(__name__)

class EmailMonitoringService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_reader = None
        self.categorizer = None
        self.current_mapping = None
        self.current_product = None
        self.current_llm_config = None
    
    async def initialize_for_mapping(self, mapping_id: int) -> bool:
        """Initialize email reader and categorizer for a specific mapping"""
        # Get mapping with product and LLM config
        result = await self.db.execute(
            select(ProductLLMMapping)
            .where(ProductLLMMapping.id == mapping_id)
            .options(
                selectinload(ProductLLMMapping.product),
                selectinload(ProductLLMMapping.llm_config)
            )
        )
        self.current_mapping = result.scalar_one_or_none()
        
        if not self.current_mapping:
            logger.error(f"Mapping {mapping_id} not found")
            return False
        
        self.current_product = self.current_mapping.product
        self.current_llm_config = self.current_mapping.llm_config
        
        if not self.current_product:
            logger.error(f"Product not found for mapping {mapping_id}")
            return False
        
        if not self.current_llm_config:
            logger.error(f"LLM Config not found for mapping {mapping_id}")
            return False
        
        # Check if product has email configuration
        if not self.current_product.email_user or not self.current_product.email_password:
            logger.error(f"Product {self.current_product.id} has no email credentials configured")
            return False
        
        # Initialize email reader with product-specific email settings
        self.email_reader = EmailReader(
            host=self.current_product.email_host or "imap.gmail.com",
            port=self.current_product.email_port or 993,
            user=self.current_product.email_user,
            password=self.current_product.email_password,
            folder=self.current_product.email_folder or "INBOX"
        )
        
        # Initialize categorizer with the mapped LLM
        self.categorizer = TicketCategorizer(
            api_key=self.current_llm_config.api_key,
            model=self.current_llm_config.llm_name,
            temperature=self.current_llm_config.temperature,
            max_tokens=self.current_llm_config.max_tokens
        )
        
        logger.info(f"Initialized email monitoring for product: {self.current_product.product_name}")
        return True
    
    async def get_mappings_with_email_config(self) -> List[Dict]:
        """Get all mappings that have email configuration"""
        result = await self.db.execute(
            select(ProductLLMMapping)
            .join(Product)
            .where(
                Product.email_user.isnot(None),
                Product.email_password.isnot(None)
            )
            .options(
                selectinload(ProductLLMMapping.product),
                selectinload(ProductLLMMapping.llm_config)
            )
        )
        mappings = result.scalars().all()
        
        return [
            {
                "id": m.id,
                "product_id": m.product.id,
                "product_name": m.product.product_name,
                "llm_config_id": m.llm_config.id,
                "llm_name": m.llm_config.llm_name,
                "email_address": m.product.email_user,
                "display_name": f"{m.product.product_name} - {m.product.email_user}"
            }
            for m in mappings
        ]
    
    async def fetch_emails(self, mapping_id: int, limit: int = 10) -> List[MonitoredEmail]:
        """Fetch emails for a specific mapping using product's email config"""
        if not await self.initialize_for_mapping(mapping_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not initialize email monitoring. Check product email configuration."
            )
        
        try:
            # Connect to email server
            if not self.email_reader.connect():
                logger.error(f"Failed to connect to email server for product {self.current_product.product_name}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to connect to email server for {self.current_product.email_user}"
                )
            
            # Fetch unread emails
            emails_data = self.email_reader.fetch_emails(limit=limit)
            
            saved_emails = []
            for email_data in emails_data:
                # Check if email already exists
                existing = await self.db.execute(
                    select(MonitoredEmail)
                    .where(MonitoredEmail.email_message_id == email_data["id"])
                )
                if existing.scalar_one_or_none():
                    continue
                
                # Parse date
                try:
                    # Try common email date formats
                    for date_format in [
                        "%a, %d %b %Y %H:%M:%S %z",
                        "%a, %d %b %Y %H:%M:%S %Z",
                        "%d %b %Y %H:%M:%S %z",
                        "%Y-%m-%d %H:%M:%S"
                    ]:
                        try:
                            received_date = datetime.strptime(email_data["date"], date_format)
                            break
                        except ValueError:
                            continue
                    else:
                        received_date = datetime.utcnow()
                except:
                    received_date = datetime.utcnow()
                
                # Save to database
                email = MonitoredEmail(
                    mapping_id=mapping_id,
                    email_message_id=email_data["id"],
                    subject=email_data["subject"][:500],
                    sender=email_data["sender"][:255],
                    received_date=received_date,
                    body=email_data["body"][:10000],  # Limit body length
                    is_processed=False
                )
                
                self.db.add(email)
                saved_emails.append(email)
                
                # Mark as read on email server
                self.email_reader.mark_as_read(email_data["id"])
            
            await self.db.commit()
            
            # Refresh to get IDs
            for email in saved_emails:
                await self.db.refresh(email)
            
            logger.info(f"Fetched {len(saved_emails)} new emails for product {self.current_product.product_name}")
            return saved_emails
            
        except Exception as e:
            logger.error(f"Error fetching emails: {e}")
            await self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error fetching emails: {str(e)}"
            )
        finally:
            self.email_reader.disconnect()
    
    async def categorize_emails(self, email_ids: Optional[List[int]] = None, 
                               mapping_id: Optional[int] = None) -> List[EmailCategorization]:
        """Categorize emails using the LLM"""
        # Build query for emails to process
        query = select(MonitoredEmail).where(MonitoredEmail.is_processed == False)
        
        if email_ids:
            query = query.where(MonitoredEmail.id.in_(email_ids))
        elif mapping_id:
            query = query.where(MonitoredEmail.mapping_id == mapping_id)
        
        query = query.options(
            selectinload(MonitoredEmail.mapping)
            .selectinload(ProductLLMMapping.product),
            selectinload(MonitoredEmail.mapping)
            .selectinload(ProductLLMMapping.llm_config)
        )
        
        result = await self.db.execute(query)
        emails = result.scalars().all()
        
        if not emails:
            return []
        
        categorizations = []
        current_mapping_id = None
        
        for email in emails:
            try:
                # Re-initialize if this email belongs to a different mapping
                if current_mapping_id != email.mapping_id:
                    if not await self.initialize_for_mapping(email.mapping_id):
                        logger.error(f"Failed to initialize for mapping {email.mapping_id}")
                        continue
                    current_mapping_id = email.mapping_id
                
                start_time = time.time()
                
                # Prepare email data for categorizer
                email_data = {
                    "id": email.email_message_id,
                    "subject": email.subject,
                    "sender": email.sender,
                    "date": email.received_date.isoformat() if email.received_date else "",
                    "body": email.body
                }
                
                # Categorize using the product's mapped LLM
                category_result = self.categorizer.categorize(email_data)
                
                processing_time = int((time.time() - start_time) * 1000)
                
                # Get or create category
                category = await self._get_or_create_category(category_result.category)
                
                # Save categorization
                categorization = EmailCategorization(
                    email_id=email.id,
                    category_id=category.id,
                    subcategory=category_result.subcategory,
                    priority=category_result.priority,
                    confidence=category_result.confidence,
                    summary=category_result.summary[:500],
                    tags=category_result.tags,
                    llm_model=self.categorizer.model,
                    processing_time_ms=processing_time
                )
                
                self.db.add(categorization)
                
                # Mark email as processed
                email.is_processed = True
                email.processed_at = datetime.utcnow()
                
                categorizations.append(categorization)
                
                logger.info(f"Categorized email {email.id} as {category_result.category}")
                
            except Exception as e:
                logger.error(f"Error categorizing email {email.id}: {e}")
                email.processing_error = str(e)[:500]
        
        await self.db.commit()
        
        # Refresh to get IDs and relationships
        for cat in categorizations:
            await self.db.refresh(cat, ["category"])
        
        return categorizations
    
    async def _get_or_create_category(self, category_name: str) -> EmailCategory:
        """Get or create an email category"""
        result = await self.db.execute(
            select(EmailCategory).where(EmailCategory.name == category_name)
        )
        category = result.scalar_one_or_none()
        
        if not category:
            category = EmailCategory(name=category_name)
            self.db.add(category)
            await self.db.flush()
            logger.info(f"Created new category: {category_name}")
        
        return category
    
    async def get_emails_by_mapping(self, mapping_id: int, 
                                    include_processed: bool = True,
                                    limit: int = 50) -> List[MonitoredEmail]:
        """Get emails for a specific mapping"""
        query = select(MonitoredEmail).where(MonitoredEmail.mapping_id == mapping_id)
        
        if not include_processed:
            query = query.where(MonitoredEmail.is_processed == False)
        
        query = query.options(
            selectinload(MonitoredEmail.categorization)
            .selectinload(EmailCategorization.category)
        )
        query = query.order_by(MonitoredEmail.received_date.desc())
        query = query.limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_email_stats(self, mapping_id: int) -> Dict:
        """Get email statistics for a mapping"""
        # Get mapping info
        await self.initialize_for_mapping(mapping_id)
        
        # Total emails
        total_result = await self.db.execute(
            select(MonitoredEmail).where(MonitoredEmail.mapping_id == mapping_id)
        )
        total = len(total_result.scalars().all())
        
        # Processed emails
        processed_result = await self.db.execute(
            select(MonitoredEmail)
            .where(
                MonitoredEmail.mapping_id == mapping_id,
                MonitoredEmail.is_processed == True
            )
        )
        processed = len(processed_result.scalars().all())
        
        # Category breakdown
        from sqlalchemy.sql import func
        stats_query = (
            select(
                EmailCategory.name,
                func.count(EmailCategorization.id).label('count'),
                func.avg(EmailCategorization.confidence).label('avg_confidence')
            )
            .join(EmailCategorization.category)
            .join(EmailCategorization.email)
            .where(MonitoredEmail.mapping_id == mapping_id)
            .group_by(EmailCategory.name)
        )
        
        result = await self.db.execute(stats_query)
        category_stats = result.all()
        
        return {
            "mapping_id": mapping_id,
            "product_name": self.current_product.product_name if self.current_product else None,
            "email_address": self.current_product.email_user if self.current_product else None,
            "total_emails": total,
            "processed_emails": processed,
            "pending_emails": total - processed,
            "category_breakdown": [
                {
                    "category": row[0],
                    "count": row[1],
                    "avg_confidence": float(row[2]) if row[2] else 0
                }
                for row in category_stats
            ]
        }