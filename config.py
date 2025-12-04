import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ============================================================================
    # AI/LLM CONFIGURATION
    # ============================================================================

    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0.3"))
    OPENAI_MAX_TOKENS = int(os.getenv("OPENAI_MAX_TOKENS", "2000"))

    # ============================================================================
    # EXTERNAL APIs
    # ============================================================================

    # Tavily (News/Research)
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
    TAVILY_MAX_RESULTS = int(os.getenv("TAVILY_MAX_RESULTS", "5"))
    TAVILY_SEARCH_DEPTH = os.getenv("TAVILY_SEARCH_DEPTH", "basic")  # basic, advanced

    # ============================================================================
    # DATABASE CONFIGURATION
    # ============================================================================

    # PostgreSQL (with SQLite fallback)
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tradl_news.db")
    
    # ChromaDB
    CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "financial_news")

    # ============================================================================
    # NER CONFIGURATION
    # ============================================================================

    # spaCy
    SPACY_MODEL = os.getenv("SPACY_MODEL", "en_core_web_sm")

    # ============================================================================
    # API CONFIGURATION
    # ============================================================================

    # FastAPI
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8000"))
    API_RELOAD = os.getenv("API_RELOAD", "true").lower() == "true"
