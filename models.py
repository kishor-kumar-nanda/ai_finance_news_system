"""
Pydantic models for API requests and responses
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

# ============================================================================
# Entity Models
# ============================================================================

class EntityExtracted(BaseModel):
    """Extracted entity from news article"""
    type: str = Field(description="Entity type: company, sector, regulator, person, event")
    name: str = Field(description="Entity name")
    confidence: float = Field(default=1.0, description="Confidence score (0-1)")

class StockImpactModel(BaseModel):
    """Stock impact analysis"""
    symbol: str = Field(description="Stock symbol (e.g., RELIANCE.NS)")
    company_name: str = Field(description="Company name")
    confidence: float = Field(description="Impact confidence (0-1)")
    impact_type: Optional[str] = Field(default="unknown", description="Impact type: direct, sector, regulatory")
    reasoning: str = Field(default="", description="Reasoning for the impact")

# ============================================================================
# Article Models
# ============================================================================

class ArticleBase(BaseModel):
    """Base article model"""
    title: str
    content: str
    url: Optional[str] = None
    source: str = "web"
    published_date: Optional[datetime] = None

class ArticleCreate(ArticleBase):
    """Article creation request"""
    pass

class ArticleResponse(ArticleBase):
    """Article response with ID"""
    id: int
    sentiment: Optional[str] = None
    summary: Optional[str] = None
    created_at: datetime
    entities: List[EntityExtracted] = []
    stock_impacts: List[StockImpactModel] = []
    is_translated: bool = False
    original_language: Optional[str] = None
    
    class Config:
        from_attributes = True

class ArticleProcessed(BaseModel):
    """Fully processed article"""
    id: int
    title: str
    content: str
    url: Optional[str]
    company: str
    ticker: str
    resolved_ticker: str
    sentiment: str
    summary: str
    current_price: str
    entities: List[EntityExtracted] = []
    stock_impacts: List[StockImpactModel] = []
    is_translated: bool = False
    original_language: Optional[str] = None

# ============================================================================
# Query Models
# ============================================================================

class SearchQuery(BaseModel):
    """Search query model"""
    search_query: str = Field(description="Optimized search query")
    justification: str = Field(description="Why this query is relevant")

class QueryRequest(BaseModel):
    """Query request"""
    query: str = Field(description="Natural language query")
    limit: int = Field(default=10, description="Maximum results to return")
    filters: Optional[dict] = Field(default=None, description="Optional filters")

class QueryResponse(BaseModel):
   """Query response"""
   results: List[ArticleProcessed]
   total: int
   query_expansion: Optional[dict] = None

# ============================================================================
# Ingestion Models
# ============================================================================

class IngestRequest(BaseModel):
    """News ingestion request"""
    query: str = Field(description="Search query for news")
    max_articles: int = Field(default=5, description="Maximum articles to fetch")

class IngestResponse(BaseModel):
    """News ingestion response"""
    articles_fetched: int
    articles_stored: int
    unique_articles: int
    processed_articles: List[ArticleProcessed]

# ============================================================================
# Stock Query Models
# ============================================================================

class StockNewsRequest(BaseModel):
    """Stock news request"""
    symbol: str = Field(description="Stock symbol (e.g., RELIANCE.NS)")
    limit: int = Field(default=10, description="Maximum results")
    include_sector: bool = Field(default=True, description="Include sector-wide news")

class StockNewsResponse(BaseModel):
    """Stock news response"""
    symbol: str
    company_name: Optional[str]
    news: List[ArticleResponse]
    sector_news: Optional[List[ArticleResponse]] = []
