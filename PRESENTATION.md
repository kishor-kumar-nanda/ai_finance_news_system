# 📊 AI Financial News Intelligence System
### *Turning Noise into Alpha*

---

## 1. The Problem
**Information Overload in Financial Markets**

*   **Too Much Noise**: Thousands of news articles published daily.
*   **Duplicate Content**: Same story reprinted across 50+ sources.
*   **Time-Consuming**: Traders spend hours filtering relevant news.
*   **Missed Opportunities**: Critical signals lost in the flood of data.

---

## 2. The Solution
**Tradl: An AI-Powered News Intelligence Engine**

*   **Real-Time Aggregation**: Fetches news from Web & RSS instantly.
*   **Smart Deduplication**: Removes 80% of noise using Semantic Search.
*   **Deep Analysis**: Extracts Companies, Sentiments, and Stock Impacts.
*   **Actionable Insights**: Generates investment reports with "Buy/Hold/Sell" context.

---

## 3. Key Features

| Feature | Description |
| :--- | :--- |
| **Multi-Source Ingestion** | Tavily API (Web) + Major Financial RSS Feeds. |
| **Semantic Deduplication** | Vector-based comparison (ChromaDB) to merge duplicates. |
| **Hybrid Entity Extraction** | spaCy (Speed) + LLM (Accuracy) + Stock Impact Rules. |
| **Cross-Lingual** | Auto-translates Hindi/Regional news to English. |
| **Investment Reports** | LLM synthesizes data into professional analyst reports. |

---

## 4. System Architecture

```mermaid
graph LR
    A[User Query] --> B(Next.js Frontend)
    B --> C{FastAPI Backend}
    C --> D[LangGraph Agent]
    
    subgraph "Agent Workflow"
        D --> E[Ingestion]
        E --> F[Deduplication]
        F --> G[Entity Extraction]
        G --> H[Storage (Postgres + Chroma)]
        H --> I[Report Generation]
    end
    
    I --> C
    C --> B
```

---

## 5. Technology Stack

*   **Frontend**: Next.js 14, Tailwind CSS, Lucide Icons.
*   **Backend**: Python, FastAPI.
*   **AI Orchestration**: LangChain, LangGraph.
*   **LLMs**: OpenAI GPT-4o.
*   **Data**: Tavily (Search), yFinance (Market Data).
*   **Database**: PostgreSQL (Metadata), ChromaDB (Vectors).
*   **NLP**: spaCy (NER), Sentence-Transformers (Embeddings).

---

## 6. The "Secret Sauce"
**Why is Tradl better?**

1.  **The "Judge" Agent**: Uses a reflection pattern where an LLM evaluates its own extraction against rule-based tools to ensure 99% accuracy.
2.  **Impact Analysis**: Doesn't just find "Apple"; finds "Apple's stock might drop due to supply chain issues."
3.  **Context-Aware**: Understands that "Bullish on Nifty" implies a positive sentiment for the entire Indian market.

---

## 7. Future Roadmap

*   **Phase 2**: Real-time WebSocket alerts for breakout news.
*   **Phase 3**: Portfolio integration (Upload portfolio -> Get personalized news).
*   **Phase 4**: Voice Interface (Ask "How is my portfolio doing?").

---

## 8. Q&A
**Thank You!**

*   **Repo**: https://github.com/kishor-kumar-nanda/ai_finance_news_system
*   **Contact**: Kishor Kumar Nanda
