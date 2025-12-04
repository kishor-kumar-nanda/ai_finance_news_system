"""
Database Manager for PostgreSQL and ChromaDB
Handles dual storage: structured data in SQL, embeddings in vector DB
"""

import chromadb
from chromadb.config import Settings
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from typing import List, Dict, Optional
from config import Config
import logging
from sentence_transformers import SentenceTransformer
from langchain_openai import OpenAIEmbeddings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# SQLAlchemy Base
Base = declarative_base()

# ============================================================================
# SQLAlchemy Models
# ============================================================================

class Article(Base):
    __tablename__ = 'articles'
    
    id = Column(Integer, primary_key=True)
    title = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    url = Column(Text)
    published_date = Column(DateTime)
    source = Column(String(100))
    sentiment = Column(String(50))  # Added
    summary = Column(Text)          # Added
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationships
    entities = relationship("Entity", back_populates="article", cascade="all, delete-orphan")
    stock_impacts = relationship("StockImpact", back_populates="article", cascade="all, delete-orphan")

class Entity(Base):
    __tablename__ = 'entities'
    
    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('articles.id'))
    entity_type = Column(String(50))  # company, sector, regulator, person, event
    entity_name = Column(String(255))
    confidence = Column(Float)
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationship
    article = relationship("Article", back_populates="entities")

class StockImpact(Base):
    __tablename__ = 'stock_impacts'
    
    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('articles.id'))
    stock_symbol = Column(String(20))
    company_name = Column(String(255))
    confidence = Column(Float)
    impact_type = Column(String(50))  # direct, sector, regulatory
    reasoning = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    
    # Relationship
    article = relationship("Article", back_populates="stock_impacts")

# ============================================================================
# Database Manager
# ============================================================================

class DatabaseManager:
    """Manages both PostgreSQL/SQLite and ChromaDB with Dual Embedding Support"""
    
    def __init__(self):
        # Initialize SQL Database
        self.engine = create_engine(Config.DATABASE_URL, echo=False)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        
        # Initialize Embedding Models
        self.local_embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.openai_embedding_model = None
        if Config.OPENAI_API_KEY:
            try:
                self.openai_embedding_model = OpenAIEmbeddings(
                    model="text-embedding-3-small",
                    openai_api_key=Config.OPENAI_API_KEY
                )
                logger.info("Enabled OpenAI Embeddings for Failover")
            except Exception as e:
                logger.warning(f"Could not initialize OpenAI Embeddings: {e}")

        # Initialize ChromaDB
        try:
            self.chroma_client = chromadb.PersistentClient(
                path=Config.CHROMA_PERSIST_DIR,
                settings=Settings(anonymized_telemetry=False)
            )
            
            # 1. Local Collection (Default)
            self.collection_local = self._get_or_create_collection(
                f"{Config.CHROMA_COLLECTION_NAME}_local"
            )
            
            # 2. OpenAI Collection (Failover)
            self.collection_openai = self._get_or_create_collection(
                f"{Config.CHROMA_COLLECTION_NAME}_openai"
            )
                
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    def _get_or_create_collection(self, name):
        try:
            return self.chroma_client.get_collection(name=name)
        except:
            logger.info(f"Created new ChromaDB collection: {name}")
            return self.chroma_client.create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"}
            )
    
    def get_session(self):
        """Get a new database session"""
        return self.SessionLocal()
    
    # ========================================================================
    # Article Operations
    # ========================================================================
    
    def store_article(self, article_data: Dict) -> int:
        """
        Store article in SQL and ChromaDB (Dual Embedding)
        Returns: article_id
        """
        session = self.get_session()
        try:
            # Store in SQL
            article = Article(
                title=article_data.get('title', ''),
                content=article_data.get('content', ''),
                url=article_data.get('url', ''),
                published_date=article_data.get('published_date'),
                source=article_data.get('source', 'web'),
                sentiment=article_data.get('sentiment', ''),
                summary=article_data.get('summary', '')
            )
            session.add(article)
            session.commit()
            article_id = article.id
            
            # 1. Generate Local Embedding
            local_embedding = self.local_embedding_model.encode(article_data['content']).tolist()
            
            # Store in Local Collection
            self.collection_local.add(
                documents=[article_data['content']],
                embeddings=[local_embedding],
                metadatas=[{
                    "article_id": article_id,
                    "title": article_data.get('title', ''),
                    "url": article_data.get('url', ''),
                    "source": article_data.get('source', 'web'),
                    "date": article_data.get('published_date', datetime.now()).isoformat() if article_data.get('published_date') else datetime.now().isoformat()
                }],
                ids=[str(article_id)]
            )
            
            # 2. Generate OpenAI Embedding (Failover)
            if self.openai_embedding_model:
                try:
                    openai_embedding = self.openai_embedding_model.embed_query(article_data['content'])
                    self.collection_openai.add(
                        documents=[article_data['content']],
                        embeddings=[openai_embedding],
                        metadatas=[{
                            "article_id": article_id,
                            "title": article_data.get('title', ''),
                            "url": article_data.get('url', ''),
                            "source": article_data.get('source', 'web'),
                            "date": article_data.get('published_date', datetime.now()).isoformat() if article_data.get('published_date') else datetime.now().isoformat()
                        }],
                        ids=[str(article_id)]
                    )
                    logger.info(f"Stored article {article_id} in OpenAI collection")
                except Exception as e:
                    logger.error(f"Failed to generate/store OpenAI embedding: {e}")
            
            logger.info(f"Stored article {article_id} in database")
            return article_id
            
        except Exception as e:
            session.rollback()
            logger.error(f"Failed to store article: {e}")
            raise
        finally:
            session.close()

    def store_entities(self, article_id: int, entities: List[Dict]):
        """Store extracted entities for an article"""
        session = self.get_session()
        try:
            for entity_data in entities:
                entity = Entity(
                    article_id=article_id,
                    entity_type=entity_data.get('type'),
                    entity_name=entity_data.get('name'),
                    confidence=entity_data.get('confidence', 1.0)
                )
                session.add(entity)
            session.commit()
            logger.info(f"Stored {len(entities)} entities for article {article_id}")
        except Exception as e:
            session.rollback()
            logger.error(f"Failed to store entities: {e}")
            raise
        finally:
            session.close()
    
    def store_stock_impacts(self, article_id: int, impacts: List[Dict]):
        """Store stock impact analysis"""
        session = self.get_session()
        try:
            for impact_data in impacts:
                impact = StockImpact(
                    article_id=article_id,
                    stock_symbol=impact_data.get('symbol'),
                    company_name=impact_data.get('company_name'),
                    confidence=impact_data.get('confidence'),
                    impact_type=impact_data.get('type'),
                    reasoning=impact_data.get('reasoning', '')
                )
                session.add(impact)
            session.commit()
            logger.info(f"Stored {len(impacts)} stock impacts for article {article_id}")
        except Exception as e:
            session.rollback()
            logger.error(f"Failed to store stock impacts: {e}")
            raise
        finally:
            session.close()

    def semantic_search(self, query: str, filters: Optional[Dict] = None, n_results: int = 10) -> List[Dict]:
        """
        Semantic search with Failover Strategy
        1. Try Local Embedding
        2. If max similarity < 0.3 (low confidence), try OpenAI Embedding
        """
        try:
            # 1. Try Local Search
            query_embedding_local = self.local_embedding_model.encode(query).tolist()
            
            query_params = {
                "query_embeddings": [query_embedding_local],
                "n_results": n_results
            }
            if filters:
                query_params["where"] = filters
            
            results_local = self.collection_local.query(**query_params)
            
            # Check quality of local results
            max_similarity = 0
            if results_local['distances'] and results_local['distances'][0]:
                # Chroma returns distance. Similarity = 1 - distance (approx for cosine)
                # But hnsw:space=cosine returns cosine distance (0 to 2). 
                # 0 is identical, 1 is orthogonal, 2 is opposite.
                # So similarity is roughly 1 - distance/2 or just check if distance is low.
                # Let's assume distance < 0.4 is "good".
                min_distance = results_local['distances'][0][0]
                logger.info(f"Local Search Min Distance: {min_distance}")
                
                if min_distance > 0.5 and self.openai_embedding_model:
                    logger.info("⚠️ Local search quality low. Failing over to OpenAI Embeddings...")
                    return self._semantic_search_openai(query, filters, n_results)
            
            return self._format_results(results_local)
            
        except Exception as e:
            logger.error(f"Failed to perform semantic search: {e}")
            return []

    def find_similar_articles(self, text: str, threshold: float = 0.85, n_results: int = 5) -> List[Dict]:
        """
        Find similar articles using ChromaDB (Local)
        Returns: list of similar articles with metadata
        """
        try:
            # Generate embedding locally
            embedding = self.local_embedding_model.encode(text).tolist()
            
            results = self.collection_local.query(
                query_embeddings=[embedding],
                n_results=n_results
            )
            
            # Filter results by threshold if provided
            filtered_results = {
                'ids': [[]],
                'embeddings': [[]],
                'documents': [[]],
                'metadatas': [[]],
                'distances': [[]]
            }
            
            if results['distances'] and results['distances'][0]:
                for i, distance in enumerate(results['distances'][0]):
                    # Assuming cosine distance where 0 is identical, 1 is orthogonal, 2 is opposite.
                    # A threshold of 0.85 for similarity would mean distance < 1 - 0.85 = 0.15 (if distance is 0-1)
                    # For 0-2 range, a similarity of 0.85 means distance around 1 - 0.85 = 0.15 (if normalized)
                    # Let's assume threshold is for similarity, so we want distance to be low.
                    # A common conversion for cosine distance (0 to 2) to similarity (1 to -1) is 1 - distance.
                    # So, if similarity > threshold, then 1 - distance > threshold => distance < 1 - threshold.
                    # For threshold 0.85, distance < 0.15.
                    # This is a heuristic, adjust based on actual ChromaDB distance interpretation.
                    if distance < (1 - threshold): # Adjusting for ChromaDB's cosine distance (0-2)
                        filtered_results['ids'][0].append(results['ids'][0][i])
                        filtered_results['embeddings'][0].append(results['embeddings'][0][i])
                        filtered_results['documents'][0].append(results['documents'][0][i])
                        filtered_results['metadatas'][0].append(results['metadatas'][0][i])
                        filtered_results['distances'][0].append(results['distances'][0][i])
            
            return self._format_results(filtered_results)
            
        except Exception as e:
            logger.error(f"Failed to find similar articles: {e}")
            return []

    def _semantic_search_openai(self, query: str, filters: Optional[Dict] = None, n_results: int = 10) -> List[Dict]:
        """Fallback search using OpenAI"""
        try:
            query_embedding = self.openai_embedding_model.embed_query(query)
            
            query_params = {
                "query_embeddings": [query_embedding],
                "n_results": n_results
            }
            if filters:
                query_params["where"] = filters
                
            results = self.collection_openai.query(**query_params)
            return self._format_results(results)
        except Exception as e:
            logger.error(f"OpenAI search failed: {e}")
            return []

    def _format_results(self, results):
        search_results = []
        if results['metadatas'] and results['metadatas'][0]:
            for i, metadata in enumerate(results['metadatas'][0]):
                search_results.append({
                    'article_id': metadata['article_id'],
                    'title': metadata.get('title', ''),
                    'url': metadata.get('url', ''),
                    'distance': results['distances'][0][i],
                    'metadata': metadata
                })
        return search_results
    
    def get_stock_news(self, stock_symbol: str, limit: int = 10) -> List[Dict]:
        """Get all news for a specific stock"""
        session = self.get_session()
        try:
            impacts = session.query(StockImpact, Article).join(Article).filter(
                StockImpact.stock_symbol == stock_symbol
            ).order_by(Article.created_at.desc()).limit(limit).all()
            
            results = []
            for impact, article in impacts:
                results.append({
                    'id': article.id,  # Changed from article_id
                    'title': article.title,
                    'content': article.content,
                    'url': article.url,
                    'published_date': article.published_date,
                    'source': article.source,
                    'sentiment': article.sentiment,  # Added
                    'summary': article.summary,      # Added
                    'created_at': article.created_at,  # Added
                    'confidence': impact.confidence,
                    'impact_type': impact.impact_type,
                    'reasoning': impact.reasoning
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to get stock news: {e}")
            return []
        finally:
            session.close()
    
    def get_article_by_id(self, article_id: int) -> Optional[Dict]:
        """Get full article details by ID"""
        session = self.get_session()
        try:
            article = session.query(Article).filter(Article.id == article_id).first()
            if not article:
                return None
            
            return {
                'id': article.id,
                'title': article.title,
                'content': article.content,
                'url': article.url,
                'published_date': article.published_date,
                'source': article.source,
                'sentiment': article.sentiment,  # Added
                'summary': article.summary,      # Added
                'created_at': article.created_at,  # Added
                'entities': [{'type': e.entity_type, 'name': e.entity_name, 'confidence': e.confidence} for e in article.entities],
                'stock_impacts': [
                    {
                        'symbol': s.stock_symbol,
                        'company_name': s.company_name or "",  # Handle None
                        'confidence': s.confidence,
                        'impact_type': s.impact_type or "unknown",  # Handle None
                        'reasoning': s.reasoning or ""  # Handle None
                    } for s in article.stock_impacts
                ]
            }
        except Exception as e:
            logger.error(f"Failed to get article: {e}")
            return None
        finally:
            session.close()

# ============================================================================
# Singleton instance
# ============================================================================

_db_manager = None

def get_db_manager() -> DatabaseManager:
    """Get or create database manager singleton"""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager
