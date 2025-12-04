"""
Context-Aware Query Processor
Handles hierarchical query expansion and semantic search
"""

from typing import List, Dict, Optional
from database import get_db_manager
from entity_extractor import get_entity_extractor
from stock_impact import COMPANY_TICKER_MAP, SECTOR_STOCKS
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from langchain_openai import ChatOpenAI
from config import Config
from pydantic import BaseModel, Field

class QueryPlan(BaseModel):
    """Plan for answering the user query"""
    reasoning: str = Field(description="Thought process for how to answer the query")
    search_queries: List[str] = Field(description="List of specific search queries to run against the database")
    filters: Optional[Dict] = Field(description="Filters to apply (e.g., specific entities)")

class QueryProcessor:
    """Context-aware query processing with ReAct-style reasoning"""
    
    def __init__(self):
        self.db = get_db_manager()
        self.entity_extractor = get_entity_extractor()
        self.llm = ChatOpenAI(
            model=Config.OPENAI_MODEL,
            temperature=0,
            api_key=Config.OPENAI_API_KEY
        )
        self.planner = self.llm.with_structured_output(QueryPlan)
    
    def process_query(self, query: str, limit: int = 10) -> Dict:
        """
        Process query with ReAct reasoning
        """
        # 1. Reason & Plan (ReAct Step 1: Thought)
        plan = self.planner.invoke(f"""
        User Query: "{query}"
        
        Available Tools:
        - Semantic Search (finds articles by meaning)
        - Entity Filters (company, sector, regulator)
        
        Task:
        Analyze the query. Break it down into specific search steps.
        If the user asks about a specific company, include it in filters.
        If comparing two companies, search for both.
        """)
        
        logger.info(f"Query Plan: {plan.reasoning}")
        
        # 2. Execute Search (ReAct Step 2: Action)
        all_results = []
        seen_ids = set()
        
        # Execute each search query from the plan
        for sub_query in plan.search_queries:
            results = self.db.semantic_search(
                query=sub_query,
                filters=plan.filters,
                n_results=limit
            )
            
            for res in results:
                if res['article_id'] not in seen_ids:
                    all_results.append(res)
                    seen_ids.add(res['article_id'])
        
        # 3. Synthesize/Rank (ReAct Step 3: Observation/Response)
        # For now, just return the aggregated results
        
        # Get full article details
        detailed_results = []
        for result in all_results[:limit]:
            article = self.db.get_article_by_id(result['article_id'])
            if article:
                detailed_results.append(article)
        
        return {
            "results": detailed_results,
            "total": len(detailed_results),
            "query_expansion": {
                "reasoning": plan.reasoning,
                "queries": plan.search_queries
            }
        }
    
    def _expand_query(self, query: str, entities: Dict) -> Dict:
        """
        Expand query based on entity relationships
        
        Examples:
        - "HDFC Bank news" → Direct + Banking sector
        - "Banking sector" → All banking stocks
        - "RBI policy" → Regulator-specific + affected sectors
        """
        expansion = {
            "query_type": "general",
            "direct_entities": [],
            "expanded_companies": [],
            "sectors": [],
            "filters": None
        }
        
        # Check for company mentions
        if entities.get('companies'):
            expansion["query_type"] = "company"
            for company in entities['companies']:
                company_name = company['name'].lower()
                
                # Find ticker
                if company_name in COMPANY_TICKER_MAP:
                    symbol, full_name = COMPANY_TICKER_MAP[company_name]
                    expansion["direct_entities"].append({
                        "type": "company",
                        "name": full_name,
                        "symbol": symbol
                    })
                    
                    # Expand to sector
                    sector = self._get_company_sector(symbol)
                    if sector:
                        expansion["sectors"].append(sector)
                        # Add other companies in sector
                        if sector in SECTOR_STOCKS:
                            for sym, name, _ in SECTOR_STOCKS[sector]:
                                if sym != symbol:
                                    expansion["expanded_companies"].append({
                                        "symbol": sym,
                                        "name": name,
                                        "reason": f"Same sector ({sector})"
                                    })
        
        # Check for sector mentions
        elif entities.get('sectors'):
            expansion["query_type"] = "sector"
            for sector_entity in entities['sectors']:
                sector = sector_entity['name']
                expansion["sectors"].append(sector)
                
                # Add all companies in sector
                if sector in SECTOR_STOCKS:
                    for symbol, name, _ in SECTOR_STOCKS[sector]:
                        expansion["expanded_companies"].append({
                            "symbol": symbol,
                            "name": name,
                            "reason": f"Part of {sector} sector"
                        })
        
        # Check for regulator mentions
        elif entities.get('regulators'):
            expansion["query_type"] = "regulatory"
            for regulator in entities['regulators']:
                expansion["direct_entities"].append({
                    "type": "regulator",
                    "name": regulator['name']
                })
                
                # Expand to affected sectors
                affected_sectors = self._get_regulator_sectors(regulator['name'])
                expansion["sectors"].extend(affected_sectors)
        
        else:
            # Semantic/theme-based query
            expansion["query_type"] = "semantic"
        
        return expansion
    
    def _get_company_sector(self, symbol: str) -> Optional[str]:
        """Get sector for a company symbol"""
        for sector, stocks in SECTOR_STOCKS.items():
            if any(symbol == s[0] for s in stocks):
                return sector
        return None
    
    def _get_regulator_sectors(self, regulator: str) -> List[str]:
        """Get sectors affected by regulator"""
        regulator_map = {
            "RBI": ["Banking"],
            "SEBI": ["Banking", "IT", "Auto", "Pharma", "Energy", "FMCG"],
            "TRAI": ["Telecom"],
            "IRDAI": []
        }
        return regulator_map.get(regulator, [])
    
    def get_stock_news(self, symbol: str, include_sector: bool = True, limit: int = 10) -> List[Dict]:
        """Get news for a specific stock with optional sector news"""
        # Direct stock news
        direct_news = self.db.get_stock_news(symbol, limit=limit)
        
        if not include_sector:
            return direct_news
        
        # Add sector news
        sector = self._get_company_sector(symbol)
        if sector and sector in SECTOR_STOCKS:
            # Get news for other companies in sector
            sector_symbols = [s[0] for s in SECTOR_STOCKS[sector] if s[0] != symbol]
            
            sector_news = []
            for sec_symbol in sector_symbols[:3]:  # Limit to 3 other companies
                news = self.db.get_stock_news(sec_symbol, limit=2)
                sector_news.extend(news)
            
            return {
                "direct_news": direct_news,
                "sector_news": sector_news[:5]  # Limit sector news
            }
        
        return {"direct_news": direct_news, "sector_news": []}

# ============================================================================
# Singleton instance
# ============================================================================

_query_processor = None

def get_query_processor() -> QueryProcessor:
    """Get or create query processor singleton"""
    global _query_processor
    if _query_processor is None:
        _query_processor = QueryProcessor()
    return _query_processor
