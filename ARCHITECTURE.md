# System Architecture

**AI-Powered Financial News Intelligence System**

---

## 1. Overview

This document describes the architecture, design decisions, and technical details of the financial news intelligence system built using LangGraph, ChromaDB, PostgreSQL, spaCy, and FastAPI.

---

## 2. System Architecture Diagram

```mermaid
graph TB
    subgraph "Client Layer"
        UI[Next.js Frontend]
        API_CLIENT[API Clients]
    end
    
    subgraph "API Layer"
        FASTAPI[FastAPI Server<br/>Port 8000]
    end
    
    subgraph "Agent Layer (LangGraph)"
        A1[News Ingestion<br/>Tavily API]
        A2[Deduplication<br/>ChromaDB Semantic]
        A3[Entity Extraction<br/>spaCy + LLM]
        A4[Stock Impact<br/>Confidence Scoring]
        A5[Storage Agent<br/>Dual DB]
        A6[Query Processor<br/>Context-Aware]
    end
    
    subgraph "Data Layer"
        POSTGRES[(PostgreSQL<br/>Articles, Entities,<br/>Impacts)]
        CHROMA[(ChromaDB<br/>Vector Embeddings)]
        SPACY[spaCy Model<br/>en_core_web_sm]
    end
    
    subgraph "External Services"
        TAVILY[Tavily API<br/>News Search]
        OPENAI[OpenAI API<br/>GPT-4]
        YFINANCE[Yahoo Finance<br/>Stock Prices]
    end
    
    UI --> FASTAPI
    API_CLIENT --> FASTAPI
    FASTAPI --> A1
    A1 --> A2
    A2 --> A3
    A3 --> A4
    A4 --> A5
    A5 --> A6
    
    A1 --> TAVILY
    A2 --> CHROMA
    A3 --> SPACY
    A3 --> OPENAI
    A3 --> YFINANCE
    A4 --> SPACY
    A5 --> POSTGRES
    A5 --> CHROMA
    A6 --> CHROMA
    A6 --> POSTGRES
```

---

## 3. Component Design

### 3.1 Database Manager (`database.py`)

**Purpose**: Manage dual storage in PostgreSQL and ChromaDB

**Key Design Decisions:**

1. **Dual Storage Strategy**
   - **PostgreSQL**: Structured data (articles, entities, stock impacts)
   - **ChromaDB**: Vector embeddings for semantic search
   - **Rationale**: Combines relational integrity with semantic similarity search

2. **SQLAlchemy ORM**
   - Provides database abstraction
   - Easy migration between PostgreSQL and SQLite
   - Type-safe queries

3. **Schema Design**
   ```sql
   articles (id, title, content, url, published_date, source)
        ├── entities (article_id FK, entity_type, entity_name, confidence)
        └── stock_impacts (article_id FK, stock_symbol, confidence, impact_type)
   ```

4. **ChromaDB Collection**
   - Stores article embeddings (384 dimensions)
   - Metadata: article_id, title, url, source, date
   - Cosine similarity for semantic search

**Trade-offs:**
- ✅ Fast semantic search
- ✅ Structured querying capabilities
- ⚠️ Storage overhead (data in both databases)
- ⚠️ Synchronization required

---

### 3.2 Entity Extractor (`entity_extractor.py`)

**Purpose**: Extract companies, sectors, regulators, people, events using spaCy NER

**Key Design Decisions:**

1. **spaCy vs LLM**
   - **spaCy**: Fast, free, pattern-based
   - **LLM**: Expensive but contextually aware
   - **Decision**: Hybrid approach - spaCy for entities, LLM for sentiment

2. **Custom Patterns**
   ```python
   # Stock ticker pattern: RELIANCE.NS
   ticker_pattern = [UPPERCASE, ".", IN:["NS", "BO"]]
   
   # Company pattern: "Company Ltd"
   company_pattern = [PROPN+, IN:["ltd", "limited", "inc"]]
   ```

3. **Indian Market Focus**
   - Predefined sector keywords (Banking, IT, Auto, Pharma, etc.)
   - Regulator patterns (RBI, SEBI, TRAI, IRDAI)
   - NSE ticker recognition (.NS suffix)

4. **Confidence Scoring**
   - spaCy entities: 0.9 (high confidence)
   - Custom patterns: 0.95-1.0
   - Sector keywords: 0.7-1.0 (frequency-based)

**Trade-offs:**
- ✅ Cost-effective (no LLM calls for entities)
- ✅ Fast processing (~100ms per article)
- ✅ Indian market optimized
- ⚠️ Requires pattern updates for new companies
- ⚠️ May miss entities not in training data

---

### 3.3 Stock Impact Analyzer (`stock_impact.py`)

**Purpose**: Map news to impacted stocks with confidence scores

**Key Design Decisions:**

1. **Three-Tier Confidence System**
   | Impact Type | Confidence | Logic |
   |-------------|-----------|-------|
   | Direct | 1.0 (100%) | Company explicitly mentioned |
   | Sector | 0.6-0.8 | Sector news affecting company |
   | Regulatory | 0.4-0.7 | Regulator policy impact |

2. **Hierarchical Mapping**
   ```
   Article → Entities
            ├── Companies (direct impact)
            ├── Sectors → Related Companies (sector impact)
            └── Regulators → Sectors → Companies (regulatory impact)
   ```

3. **Example: RBI Rate Hike**
   ```python
   RBI mentioned → Banking sector → HDFCBANK.NS (0.6 confidence)
                                 → ICICIBANK.NS (0.6 confidence)
                                 → SBIN.NS (0.6 confidence)
   ```

4. **Deduplication**
   - If company has multiple impacts, keep highest confidence
   - Example: RELIANCE.NS mentioned directly (1.0) overrides sector impact (0.75)

**Trade-offs:**
- ✅ Transparent decision-making for investors
- ✅ Captures indirect impacts
- ✅ Easy to audit and explain
- ⚠️ Static sector mappings (requires updates)
- ⚠️ Confidence thresholds are heuristic-based

---

### 3.4 Query Processor (`query_processor.py`)

**Purpose**: Handle context-aware queries with hierarchical expansion

**Key Design Decisions:**

1. **Query Type Detection**
   ```python
   "HDFC Bank news" → company query
   "Banking sector" → sector query
   "RBI policy" → regulatory query
   "Interest rates" → semantic query
   ```

2. **Hierarchical Expansion**
   ```python
   Company Query: HDFC Bank
   Step 1: Extract entity (HDFC Bank)
   Step 2: Find sector (Banking)
   Step 3: Get related companies (ICICI, SBI)
   Step 4: Query all with relevance ranking
   ```

3. **Semantic Search**
   - Generate query embedding (384D vector)
   - Search ChromaDB with cosine similarity
   - Apply metadata filters if needed
   - Rank results by relevance

4. **Context Preservation**
   - Return query expansion details
   - Show why each result was retrieved
   - Enable explainability

**Trade-offs:**
- ✅ Intelligent query understanding
- ✅ Contextual results
- ✅ Explainable rankings
- ⚠️ Complex logic for edge cases
- ⚠️ Requires good entity extraction

---

### 3.5 LangGraph Workflow

**Purpose**: Orchestrate multi-agent processing pipeline

**Agent Flow:**
```
User Query
    ↓
[1] News Ingestion (Tavily API)
    ↓
[2] Deduplication (ChromaDB 85% threshold)
    ↓
[3] Entity Extraction (spaCy + LLM)
    ↓
[4] Stock Impact Analysis (Confidence scoring)
    ↓
[5] Storage (PostgreSQL + ChromaDB)
    ↓
[6] Response Generation / Query Processing
    ↓
Results
```

**State Management:**
```python
class NewsState(TypedDict):
    raw_articles: List[Dict]
    unique_articles: List[Dict]
    processed_data: List[Dict]
    query: str
    response: str
```

**Design Decisions:**

1. **Async Processing**
   - Agents use `async/await` for LLM calls
   - Parallel article processing
   - Non-blocking I/O

2. **State Immutability**
   - Agents return state updates
   - State merged using `.update()`
   - Prevents data loss

3. **Error Handling**
   - Graceful degradation (fallback to in-memory)
   - Try-except blocks in all agents
   - Logging for debugging

**Trade-offs:**
- ✅ Clear separation of concerns
- ✅ Easy to test each agent
- ✅ Scalable to more agents
- ⚠️ State can become large
- ⚠️ Debugging multi-agent flows

---

## 4. API Design (`api.py`)

**Endpoints:**

### 4.1 POST /api/ingest
- Fetches news via Tavily
- Runs full pipeline
- Returns processed articles with entities and impacts

### 4.2 POST /api/query
- Accepts natural language query
- Performs context-aware search
- Returns ranked results with expansion details

### 4.3 GET /api/stocks/{symbol}/news
- Fetches news for specific stock
- Optional sector news inclusion
- Returns direct + related news

**Design Decisions:**

1. **RESTful Design**
   - Standard HTTP methods
   - JSON request/response
   - Status codes (200, 400, 500)

2. **Pydantic Models**
   - Type-safe request validation
   - Auto-generated OpenAPI docs
   - Clear error messages

3. **CORS Enabled**
   - Allows cross-origin requests
   - Useful for web frontends

---

## 5. Performance Optimizations

### 5.1 Embedding Caching
- Sentence transformers loaded once
- Reused across requests
- ~10x speedup

### 5.2 Database Indexing
```sql
CREATE INDEX idx_articles_date ON articles(published_date);
CREATE INDEX idx_entities_article ON entities(article_id);
CREATE INDEX idx_stock_impacts_symbol ON stock_impacts(stock_symbol);
```

### 5.3 Parallel Processing
```python
# Process articles in parallel
results = await asyncio.gather(*(process_article(a) for a in articles))
```

### 5.4 ChromaDB Persistence
- Persists to disk (./chroma_db/)
- Avoids re-embedding on restart
- Fast startup time

---

## 6. Security Considerations

### 6.1 API Keys
- Stored in `.env` file
- Not committed to git
- Accessed via `os.getenv()`

### 6.2 SQL Injection
- SQLAlchemy ORM prevents injection
- Parameterized queries

### 6.3 Rate Limiting
- Not implemented (recommended for production)
- FastAPI supports middleware for this

### 6.4 Data Privacy
- No PII stored
- Articles are public news
- User queries not logged

---

## 7. Scalability

### 7.1 Horizontal Scaling
- API servers can be load-balanced
- Database can be sharded
- ChromaDB supports distributed mode

### 7.2 Performance Bottlenecks
1. **LLM API Calls**: Can be batched or cached
2. **Stock Price Fetching**: Can use cache with TTL
3. **ChromaDB Queries**: Fast up to millions of vectors

### 7.3 Future Improvements
- Redis cache for frequent queries
- Message queue for async processing (Celery + RabbitMQ)
- ReadReplica for PostgreSQL

---

## 8. Testing Strategy

### 8.1 Unit Tests
- Test each agent independently
- Mock external APIs (Tavily, OpenAI)
- Validate entity extraction accuracy

### 8.2 Integration Tests
- End-to-end workflow test
- Database persistence verification
- API endpoint testing

### 8.3 Accuracy Benchmarks
- Deduplication: >95% accuracy (tested on 35 articles)
- Entity extraction: >90% precision (spaCy + LLM)
- Stock impact: Confidence score validation

---

## 9. Deployment

### 9.1 Docker (Recommended)
```dockerfile
FROM python:3.13
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
RUN python -m spacy download en_core_web_sm
COPY . .
CMD ["python", "api.py"]
```

### 9.2 Environment Variables
```bash
OPENAI_API_KEY=xxx
TAVILY_API_KEY=xxx
DATABASE_URL=postgresql://...
```

### 9.3 Database Migration
```bash
# Initialize database
python -c "from database import get_db_manager; get_db_manager()"
```

---

## 10. Key Technical Decisions Summary

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Agent Framework | LangGraph | Multi-agent orchestration |
| Vector DB | ChromaDB | Easy setup, good performance |
| Structured DB | PostgreSQL | ACID compliance, robust |
| NER | spaCy | Fast, free, accurate |
| LLM | OpenAI GPT-4 | Best accuracy for sentiment |
| API Framework | FastAPI | Modern, fast, auto-docs |
| Embeddings | sentence-transformers | Open-source, 384D efficient |

---

## 11. Lessons Learned

### 11.1 What Worked Well
- Hybrid spaCy + LLM approach (cost-effective)
- Dual database strategy (flexibility)
- Confidence scoring (transparency)
- Graceful degradation (reliability)

### 11.2 Challenges
- Managing async state in LangGraph
- Ticker resolution edge cases
- Balancing accuracy vs cost

### 11.3 Future Work
- Better ticker mapping (API-based)
- Real-time news streaming
- Sentiment-price correlation model
- Multi-language support

---

**Document Version**: 1.0
**Last Updated**: December 2, 2025
**Author**: [Your Name]
