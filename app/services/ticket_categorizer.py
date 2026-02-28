# app/services/ticket_categorizer.py
from typing import Dict, Optional, List
import logging
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)

class TicketCategory:
    def __init__(self, category: str, subcategory: Optional[str], priority: str,
                 confidence: float, summary: str, tags: List[str]):
        self.category = category
        self.subcategory = subcategory
        self.priority = priority
        self.confidence = confidence
        self.summary = summary
        self.tags = tags

class TicketCategorizer:
    CATEGORIES = [
        "Technical Support", "Billing & Payment", "Account Management",
        "Feature Request", "Bug Report", "Product Inquiry",
        "Refund Request", "General Inquiry", "Security Issue", "Integration Help"
    ]
    
    def __init__(self, api_key: str, model: str, temperature: float = 0.3):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        
        self.llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=temperature,
        )
        
        self.prompt_template = ChatPromptTemplate.from_messages([
            SystemMessage(content=f"""You are an expert support ticket categorization agent.
Available Categories: {', '.join(self.CATEGORIES)}

For each ticket, provide:
1. Category (from list)
2. Subcategory (if applicable)
3. Priority (low/medium/high/urgent)
4. Confidence (0.0-1.0)
5. Summary (1-2 sentences)
6. Tags (comma-separated)"""),
            HumanMessage(content="""Subject: {subject}
From: {sender}
Date: {date}
Content:
{body}

Provide categorization in this format:
Category: [name]
Subcategory: [name or None]
Priority: [level]
Confidence: [0.0-1.0]
Summary: [text]
Tags: [tag1, tag2]""")
        ])
    
    def categorize(self, email_data: Dict) -> TicketCategory:
        try:
            messages = self.prompt_template.format_messages(
                subject=email_data.get("subject", ""),
                sender=email_data.get("sender", ""),
                date=email_data.get("date", ""),
                body=email_data.get("body", "")[:2000]
            )
            
            response = self.llm.invoke(messages)
            content = response.content if isinstance(response.content, str) else str(response.content)
            
            return self._parse_response(content)
            
        except Exception as e:
            logger.error(f"Categorization error: {e}")
            return TicketCategory(
                category="General Inquiry",
                subcategory=None,
                priority="medium",
                confidence=0.0,
                summary="Error during categorization",
                tags=["error"]
            )
    
    def _parse_response(self, content: str) -> TicketCategory:
        # Same parsing logic as your original code
        category = "General Inquiry"
        subcategory = None
        priority = "medium"
        confidence = 0.7
        summary = ""
        tags = []
        
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith("Category:"):
                category = line.replace("Category:", "").strip()
            elif line.startswith("Subcategory:"):
                val = line.replace("Subcategory:", "").strip()
                if val.lower() not in ["none", "null", ""]:
                    subcategory = val
            elif line.startswith("Priority:"):
                priority = line.replace("Priority:", "").strip().lower()
            elif line.startswith("Confidence:"):
                try:
                    confidence = float(line.replace("Confidence:", "").strip())
                except:
                    pass
            elif line.startswith("Summary:"):
                summary = line.replace("Summary:", "").strip()
            elif line.startswith("Tags:"):
                tags = [t.strip() for t in line.replace("Tags:", "").split(',') if t.strip()]
        
        return TicketCategory(
            category=category,
            subcategory=subcategory,
            priority=priority,
            confidence=min(1.0, max(0.0, confidence)),
            summary=summary,
            tags=tags
        )