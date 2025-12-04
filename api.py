"""
FastAPI App for Financial News Intelligence.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
from pydantic import BaseModel, Field
import asyncio
from datetime import datetime
import logging

from models import (
    IngestRequest, IngestResponse,
    QueryRequest, QueryResponse,
    StockNewsRequest, StockNewsResponse,
    ArticleResponse, ArticleProcessed,
    EntityExtracted, StockImpactModel
)
from database import get_db_manager
from entity_extractor import get_entity_extractor
from stock_impact import get_stock_impact_analyzer
from query_processor import get_query_processor

# Import from agent
from agent import (
    SearchQuery,
    prepare_query,
    news_ingestion_agent,
    deduplication_agent,
    entity_agent,
    storage_agent,
    llm
)
from sentence_transformers import SentenceTransformer
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Init FastAPI
app = FastAPI(
    title="Financial News Intelligence API",
    description="AI-powered news analysis with semantic search and stock impact analysis",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Init components
db_manager = get_db_manager()
entity_extractor = get_entity_extractor()
stock_impact_analyzer = get_stock_impact_analyzer()
query_processor = get_query_processor()
# embedding_model moved to database.py

# ============================================================================
# Health Check
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Financial News Intelligence API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "health": "/health",
            "ingest": "/api/ingest",
            "query": "/api/query",
            "stock_news": "/api/stocks/{symbol}/news"
        }
    }

@app.get("/health")
async def health_check():
    """Health check."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "database": "operational",
            "chromadb": "operational",
            "spacy": "operational",
            "embeddings": "operational"
        }
    }

# ============================================================================
# News Ingestion API
# ============================================================================

@app.post("/api/ingest", response_model=IngestResponse)
async def ingest_news(request: IngestRequest):
    """
    Ingest and process news.
    """
    try:
        logger.info(f"Ingesting news for query: {request.query}")
        
        # Optimize query
        structured_llm = llm.with_structured_output(SearchQuery)
        query_output = await structured_llm.ainvoke(f"Find latest financial news about: {request.query}")
        
        # Prepare state
        initial_state = prepare_query(query_output, max_articles=request.max_articles)
        
        # Fetch news
        state = news_ingestion_agent(initial_state)
        articles_fetched = len(state.get('raw_articles', []))
        
        # Deduplication
        dedup_result = deduplication_agent(state)
        state.update(dedup_result)
        unique_articles = len(state.get('unique_articles', []))
        
        # Entity extraction & impact analysis
        state_with_entities = await entity_agent(state)
        state.update(state_with_entities)
        
        # Process with stock impacts
        processed_articles = []
        for article_data in state.get('processed_data', []):
            # Extract entities
            entities = entity_extractor.extract_entities(article_data['content'])
            
            # Analyze impacts
            impacts = stock_impact_analyzer.analyze_impact(
                article_data['content'],
                article_data.get('title', '')
            )
            
            # Store in DB
            article_id = db_manager.store_article(article_data)
            
            # Store entities
            all_entities = []
            for entity_type in ['companies', 'sectors', 'regulators', 'people', 'events']:
                for entity in entities.get(entity_type, []):
                    all_entities.append(entity)
            db_manager.store_entities(article_id, all_entities)
            
            # Store impacts
            db_manager.store_stock_impacts(article_id, impacts)
            
            # Prepare response
            processed_articles.append(ArticleProcessed(
                id=article_id,
                title=article_data.get('title', ''),
                content=article_data.get('content', ''),
                url=article_data.get('url'),
                company=article_data.get('company', ''),
                ticker=article_data.get('ticker', ''),
                resolved_ticker=article_data.get('resolved_ticker', ''),
                sentiment=article_data.get('sentiment', ''),
                summary=article_data.get('summary', ''),
                current_price=article_data.get('current_price', 'N/A'),
                entities=[EntityExtracted(**e) for e in all_entities],
                stock_impacts=[StockImpactModel(**i) for i in impacts],
                is_translated=article_data.get('is_translated', False),
                original_language=article_data.get('original_language')
            ))
        
        return IngestResponse(
            articles_fetched=articles_fetched,
            articles_stored=len(processed_articles),
            unique_articles=unique_articles,
            processed_articles=processed_articles
        )
        
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Query API
# ============================================================================

@app.post("/api/query", response_model=QueryResponse)
async def query_news(request: QueryRequest):
    """
    Context-aware news query.
    """
    try:
        logger.info(f"Processing query: {request.query}")
        
        result = query_processor.process_query(
            query=request.query,
            limit=request.limit
        )
        
        # Format results
        processed_results = []
        for article in result['results']:
            # Populate company/ticker
            company = ''
            ticker = ''
            resolved_ticker = ''
            
            stock_impacts = article.get('stock_impacts', [])
            entities = article.get('entities', [])
            
            if stock_impacts:
                # Use primary impact
                primary = stock_impacts[0]
                company = primary.get('company_name', '')
                resolved_ticker = primary.get('symbol', '')
                ticker = resolved_ticker.split('.')[0] if '.' in resolved_ticker else resolved_ticker
            elif entities:
                # Find company entity
                for entity in entities:
                    if entity.get('type') == 'company':
                        company = entity.get('name', '')
                        break
            
            processed_results.append(ArticleProcessed(
                id=article['id'],
                title=article['title'],
                content=article['content'],
                url=article.get('url'),
                company=company,
                ticker=ticker,
                resolved_ticker=resolved_ticker,
                sentiment=article.get('sentiment', ''),
                summary=article.get('summary', ''),
                current_price='N/A',
                entities=[EntityExtracted(**e) for e in article.get('entities', [])],
                stock_impacts=[StockImpactModel(**i) for i in article.get('stock_impacts', [])],
                is_translated=article.get('is_translated', False),
                original_language=article.get('original_language')
            ))
        
        return QueryResponse(
            results=processed_results,
            total=result['total'],
            query_expansion=result.get('query_expansion')
        )
        
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Stock-Specific News API
# ============================================================================

@app.get("/api/stocks/{symbol}/news", response_model=StockNewsResponse)
async def get_stock_news(
    symbol: str,
    limit: int = 10,
    include_sector: bool = True
):
    """
    Get stock-specific news.
    """
    try:
        logger.info(f"Fetching news for stock: {symbol}")
        
        result = query_processor.get_stock_news(
            symbol=symbol,
            include_sector=include_sector,
            limit=limit
        )
        
        # Format response
        direct_news = []
        sector_news = []
        
        if isinstance(result, dict):
            for article in result.get('direct_news', []):
                direct_news.append(ArticleResponse(**article))
            for article in result.get('sector_news', []):
                sector_news.append(ArticleResponse(**article))
        else:
            for article in result:
                direct_news.append(ArticleResponse(**article))
        
        return StockNewsResponse(
            symbol=symbol,
            company_name=None,
            news=direct_news,
            sector_news=sector_news if include_sector else []
        )
        
    except Exception as e:
        logger.error(f"Failed to get stock news: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# AI Report Generation API
# ============================================================================

class ReportRequest(BaseModel):
    """Report generation request."""
    query: str = Field(description="Original user query")
    articles: List[Dict] = Field(description="Processed articles to analyze")

class ReportResponse(BaseModel):
    """Investment report."""
    query: str
    report: str
    generated_at: str

@app.post("/api/generate-report", response_model=ReportResponse)
async def generate_report(request: ReportRequest):
    """
    Generate investment report.
    """
    try:
        logger.info(f"Generating AI report for query: {request.query}")
        
        # Prepare summaries
        article_summaries = []
        for idx, article in enumerate(request.articles, 1):
            summary_text = f"""
Article {idx}: {article.get('title', 'N/A')}
Company: {article.get('company', 'N/A')}
Sentiment: {article.get('sentiment', 'N/A')}
Summary: {article.get('summary', 'N/A')}
Stock Impacts: {', '.join([f"{s.get('company_name')} ({s.get('symbol')})" for s in article.get('stock_impacts', [])])}
"""
            article_summaries.append(summary_text)
        
        # Create prompt
        report_prompt = f"""
You are a Senior Financial Analyst. Generate a comprehensive investment analysis report.

USER QUERY: "{request.query}"

ANALYZED ARTICLES:
{''.join(article_summaries)}

TASK:
Create a detailed, professional investment report with the following sections:

1. EXECUTIVE SUMMARY (2-3 sentences)
   - Quick overview of the market situation

2. MARKET ANALYSIS
   - Key trends identified from the news
   - Sentiment breakdown (overall market mood)
   - Major events and their potential impact

3. COMPANY-SPECIFIC INSIGHTS
   - For each mentioned company, provide:
     * Current situation
     * Sentiment analysis
     * Key risks and opportunities

4. SECTOR ANALYSIS (if applicable)
   - Broader sector trends
   - Competitive dynamics

5. INVESTMENT RECOMMENDATION
   - Clear recommendation (Buy/Hold/Sell/Monitor)
   - Rationale based on the analyzed news
   - Risk factors to consider
   - Time horizon suggestion

6. KEY TAKEAWAYS (3-5 bullet points)
   - Most important insights for quick reference

FORMAT: Use clear markdown formatting with headers, bullet points, and bold text for emphasis.
TONE: Professional but accessible. Avoid jargon where possible.
LENGTH: Comprehensive but concise (aim for 400-600 words).
"""
        
        # Generate report
        from langchain_openai import ChatOpenAI
        report_llm = ChatOpenAI(
            model=Config.OPENAI_MODEL,
            temperature=0.3,  # Slightly creative but mostly factual
            api_key=Config.OPENAI_API_KEY
        )
        
        report_content = await report_llm.ainvoke(report_prompt)
        
        return ReportResponse(
            query=request.query,
            report=report_content.content,
            generated_at=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to generate report: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Run server
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host=Config.API_HOST,
        port=Config.API_PORT,
        reload=Config.API_RELOAD
    )
