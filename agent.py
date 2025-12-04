from langchain.tools import tool
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from typing import TypedDict, List, Dict, Optional
from tavily import TavilyClient
from config import Config
import os, json, asyncio
import feedparser
from langgraph.graph import StateGraph, END
import yfinance as yf
from sklearn.metrics.pairwise import cosine_similarity
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Infrastructure imports
from database import get_db_manager
from entity_extractor import get_entity_extractor
from stock_impact import get_stock_impact_analyzer

# Load env vars before Config
load_dotenv()

# Ensure environment variables are set for libraries that need them
os.environ.setdefault("OPENAI_API_KEY", Config.OPENAI_API_KEY)
os.environ.setdefault("TAVILY_API_KEY", Config.TAVILY_API_KEY)


llm = ChatOpenAI(
    model=Config.OPENAI_MODEL,
    temperature=Config.OPENAI_TEMPERATURE,
    max_tokens=Config.OPENAI_MAX_TOKENS
)
# embedding_model moved to database.py

# Init infrastructure
try:
    db_manager = get_db_manager()
    entity_extractor = get_entity_extractor()
    stock_impact_analyzer = get_stock_impact_analyzer()
    print("✅ Infrastructure initialized: Database, spaCy NER, Stock Impact Analyzer")
except Exception as e:
    print(f"⚠️ Warning: Infrastructure initialization partial: {e}")
    db_manager = None
    entity_extractor = None
    stock_impact_analyzer = None


# State definition
class NewsState(TypedDict):
    raw_articles: List[str]
    unique_articles: List[Dict]  # After deduplication
    processed_data: List[Dict]   # With entities and impact
    query: str
    response: str
    max_articles: int  # Maximum articles to fetch

class SearchQuery(BaseModel):
    search_query: str = Field(None, description="Query that is optimized web search.")
    justification: str = Field(None, description="Why this query is relevant to the user's request.")

class ExtractedEntity(BaseModel):
    company: str = Field(description="The primary company name mentioned in the article.")
    ticker: str = Field(default="", description="The stock ticker symbol for NSE (e.g., RELIANCE.NS, TCS.NS). Leave empty if not found.")
    sentiment: str = Field(description="Overall sentiment: 'Positive', 'Negative', or 'Neutral'.")
    summary: str = Field(description="A concise, one-line summary of the news's impact on the company.")

class EntityConsensus(BaseModel):
    company: str = Field(description="The most accurate company name based on inputs")
    ticker: str = Field(description="The correct ticker symbol")
    sentiment: str = Field(description="Final sentiment")
    summary: str = Field(description="Consolidated summary")
    confidence: float = Field(description="Confidence in this consensus (0-1)")

# Company to NSE ticker mapping
COMPANY_TICKER_MAP = {
    "reliance": "RELIANCE.NS",
    "reliance industries": "RELIANCE.NS",
    "tcs": "TCS.NS",
    "tata consultancy services": "TCS.NS",
    "infosys": "INFY.NS",
    "wipro": "WIPRO.NS",
    "hdfc bank": "HDFCBANK.NS",
    "icici bank": "ICICIBANK.NS",
    "sbi": "SBIN.NS",
    "state bank of india": "SBIN.NS",
    "bharti airtel": "BHARTIARTL.NS",
    "airtel": "BHARTIARTL.NS",
    "adani": "ADANIENT.NS",
    "adani enterprises": "ADANIENT.NS",
    "adani ports": "ADANIPORTS.NS",
    "bajaj finance": "BAJFINANCE.NS",
    "maruti suzuki": "MARUTI.NS",
    "maruti": "MARUTI.NS",
    "asian paints": "ASIANPAINT.NS",
    "titan": "TITAN.NS",
    "ultratech cement": "ULTRACEMCO.NS",
    "nestle": "NESTLEIND.NS",
    "hul": "HINDUNILVR.NS",
    "hindustan unilever": "HINDUNILVR.NS",
    "itc": "ITC.NS",
    "larsen & toubro": "LT.NS",
    "l&t": "LT.NS",
    "sun pharma": "SUNPHARMA.NS",
    "dr reddy": "DRREDDY.NS",
    "cipla": "CIPLA.NS",
}

def resolve_ticker(company_name: str, llm_ticker: str = "") -> str:
    """
    Resolve company name to NSE ticker.
    """
    # If LLM provided a valid-looking ticker, use it
    if llm_ticker and (".NS" in llm_ticker or ".BO" in llm_ticker):
        return llm_ticker
    
    # Try exact match in mapping
    company_lower = company_name.lower().strip()
    if company_lower in COMPANY_TICKER_MAP:
        return COMPANY_TICKER_MAP[company_lower]
    
    # Try partial match (if company name contains a known company)
    for key, ticker in COMPANY_TICKER_MAP.items():
        if key in company_lower or company_lower in key:
            return ticker
    
    return ""  # No ticker found

@tool
def get_current_stock_price(ticker: str) -> float:
    """
    Fetch real-time closing price.
    """
    print(f"\n*** TOOL RUNNING: Checking live price for {ticker}... ***")
    try:
        # Fetch data for the last 1 day
        stock = yf.Ticker(ticker)
        data = stock.history(period="1d")

        # Get the latest closing price
        if not data.empty:
            price = data['Close'].iloc[-1]
            return f"Current Price of {ticker}: ₹{round(price, 2)}"
        else:
            return f"Error: Could not retrieve data for {ticker}. Ticker might be wrong."
    except Exception as e:
        return f"Error fetching price for {ticker}: {e}"

def fetch_rss_feeds(limit: int = 5) -> List[Dict]:
    """
    Fetch news from Indian financial RSS feeds.
    """
    rss_urls = [
        "https://www.moneycontrol.com/rss/marketreports.xml",
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://www.livemint.com/rss/markets",
        "https://www.financialexpress.com/feed/"
    ]
    
    articles = []
    print(f"   📡 Polling {len(rss_urls)} RSS feeds...")
    
    for url in rss_urls:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:2]:  # Top 2 from each feed
                articles.append({
                    "url": entry.link,
                    "title": entry.title,
                    "content": entry.summary if 'summary' in entry else entry.title,
                    "source": "rss",
                    "published_date": entry.published if 'published' in entry else None
                })
        except Exception as e:
            print(f"   ! Failed to fetch RSS {url}: {e}")
            
    print(f"   ✓ Fetched {len(articles)} articles from RSS feeds.")
    return articles

async def translation_agent(state: NewsState):
    """
    Translates non-English articles to English using LLM.
    """
    print(f"\\n[2.5] Checking for translation needs...")
    unique_articles = state["unique_articles"]
    translated_articles = []
    
    for article in unique_articles:
        # Heuristic: Check for Hindi characters
        # In production, use a proper language detection library
        is_hindi = any('\u0900' <= char <= '\u097f' for char in article['title'])
        
        if is_hindi:
            print(f"   🌐 Translating: {article['title'][:30]}...")
            try:
                prompt = f"""
                Translate the following financial news to English. Maintain financial terminology.
                
                Title: {article['title']}
                Content: {article['content']}
                
                Return JSON: {{ "title": "...", "content": "..." }}
                """
                
                response = await llm.ainvoke(prompt)
                # Naive parsing, assuming LLM follows instructions. 
                # In production, use with_structured_output
                try:
                    # Clean markdown code blocks if present
                    content = response.content.replace('```json', '').replace('```', '').strip()
                    translated = json.loads(content)
                    
                    article['original_title'] = article['title']
                    article['original_content'] = article['content']
                    article['title'] = translated.get('title', article['title'])
                    article['content'] = translated.get('content', article['content'])
                    article['is_translated'] = True
                    article['original_language'] = 'hi'
                    print(f"     ✓ Translated to: {article['title'][:30]}...")
                except Exception as e:
                    print(f"     ! Translation parse error: {e}")
            except Exception as e:
                print(f"     ! Translation failed: {e}")
        
        translated_articles.append(article)
        
    return {"unique_articles": translated_articles}



def prepare_query(query_output: SearchQuery, max_articles: int = 5) -> NewsState:
    """Set initial state with optimized query."""
    print(f"Starting with optimized query: {query_output.search_query}")
    return {
        "query": query_output.search_query,
        "raw_articles": [],
        "unique_articles": [],
        "processed_data": [],
        "response": "",
        "max_articles": max_articles
    }


def news_ingestion_agent(state: NewsState):
    print(f"\n🚀 Fetching News for: '{state['query']}'")

    # Check if query exists
    if not state.get('query'):
        print("Error: No search query found in state.")
        return state

    raw_articles = []
    try:
        # Check Tavily API key
        tavily_api_key = Config.TAVILY_API_KEY
        print(f"DEBUG: TAVILY_API_KEY = '{tavily_api_key[:10]}...' (length: {len(tavily_api_key)})") if tavily_api_key else print("DEBUG: TAVILY_API_KEY is empty!")
        if not tavily_api_key:
            print("Warning: TAVILY_API_KEY not set. Cannot fetch articles.")

            # Return dummy data
            raw_articles.append({
                "url": "N/A",
                "title": "Error: API Key Missing",
                "content": "Please set TAVILY_API_KEY in .env file."
            })
        else:
            client = TavilyClient(api_key=tavily_api_key)

            response = client.search(
                query=state["query"],
                max_results=state.get("max_articles", 5),  # Use from state, default to 5
                topic="news"
            )

            for result in response.get("results", []):
                article_data = {
                    "url": result.get("url", "N/A"),
                    "title": result.get("title", "No Title"),
                    "content": result.get("content", "No Content"),
                    "source": "web"
                }
                raw_articles.append(article_data)

                print(f"Found: {article_data['title'][:50]}...")
                # print(f"   🔗 Link: {article_data['url']}")
            
            # Add RSS feeds
            rss_articles = fetch_rss_feeds(limit=2)
            raw_articles.extend(rss_articles)


    except Exception as e:
        print(f"An error occurred during Tavily search: {e}")
        # Return empty list or error object for next node to handle it
        return {"raw_articles": []}

    print(f"Total articles fetched: {len(raw_articles)}")
    return {"raw_articles": raw_articles}

def check_if_articles_found(state: NewsState):
    """Conditional Edge Logic"""
    if len(state.get("raw_articles", [])) > 0:
        return "continue"
    return "stop"

def deduplication_agent(state: NewsState):
    """
    Deduplicate using ChromaDB or fallback to cosine similarity.
    """
    print(f"Removing duplicate articles...")
    articles = state["raw_articles"]
    if not articles:
        print("Error: No articles found in state.")
        return {"unique_articles": []}
    
    unique_articles = []
    dropped_count = 0
    
    # Use ChromaDB
    if db_manager:
        for article in articles:
            # Check for duplicates in ChromaDB
            content = f"{article.get('title', '')} {article.get('content', '')}"
            similar = db_manager.find_similar_articles(content, threshold=0.85, n_results=1)
            
            if similar:
                # Duplicate found
                print(f"-- Dropping duplicate: '{article['title'][:30]}...' (Similar to existing article)")
                dropped_count += 1
            else:
                # Unique article
                unique_articles.append(article)
    else:
        # Fallback: In-memory deduplication
        print("⚠️ Using fallback in-memory deduplication")
        from sentence_transformers import SentenceTransformer
        temp_embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        titles = [article['title'] for article in articles]
        embeddings = temp_embedding_model.encode(titles)
        similarity_matrix = cosine_similarity(embeddings)
        
        dropped_indices = set()
        for i in range(len(articles)):
            if i in dropped_indices:
                continue
            unique_articles.append(articles[i])
            for j in range(i + 1, len(articles)):
                if similarity_matrix[i][j] > 0.85:
                    dropped_indices.add(j)
                    dropped_count += 1
                    print(f"-- Dropping duplicate: '{articles[j]['title'][:30]}...'")
    
    print(f"   - Kept {len(unique_articles)} unique out of {len(articles)}.")
    return {"unique_articles": unique_articles}


async def entity_agent(state: NewsState):
    """
    Extract entities using spaCy + LLM hybrid approach.
    """
    print(f"\n[3] Extracting Entities (Companies/Sentiments)...")
    unique_articles = state["unique_articles"]
    
    # Hybrid approach: spaCy + LLM with Reflection
    structured_llm_entity = llm.with_structured_output(ExtractedEntity)
    structured_llm_judge = llm.with_structured_output(EntityConsensus)

    async def process_article(article):
        content_text = f"{article.get('title', '')} {article.get('content', '')}"
        
        try:
            # Phase 1: Generation (Parallel)
            
            # 1. Run spaCy
            spacy_task = asyncio.to_thread(entity_extractor.extract_entities, content_text)
            
            # 2. Run Stock Impact Analyzer
            impact_task = asyncio.to_thread(stock_impact_analyzer.analyze_impact, article.get('content', ''), article.get('title', ''))
            
            # 3. Run LLM Extraction
            prompt_extract = f"""
            Analyze this news snippet:
            "{article['content'][:1000]}"

            Extract:
            1. Company Name - The full company name mentioned.
            2. Ticker Symbol - NSE ticker if Indian (suffix .NS).
            3. Sentiment - Positive, Negative, or Neutral.
            4. Summary - A concise one-line summary.
            """
            llm_task = structured_llm_entity.ainvoke(prompt_extract)
            
            # Await parallel tasks
            spacy_entities, stock_impacts, llm_result = await asyncio.gather(spacy_task, impact_task, llm_task)
            
            llm_data = llm_result.model_dump()
            
            # Phase 2: Reflection
            
            # Prepare evidence
            spacy_companies = [c['name'] for c in spacy_entities.get('companies', [])]
            impact_companies = [i.get('company_name') for i in stock_impacts]
            
            reflection_prompt = f"""
            You are a Senior Financial Editor (The Judge). Resolve conflicts between extraction tools.
            
            Input Text: "{article['title']}"
            
            Tool 1 (spaCy NER): Found companies: {spacy_companies}
            Tool 2 (Rule-Based Impact): Found impacts: {impact_companies}
            Tool 3 (LLM Analyst): Proposed {llm_data.get('company')} ({llm_data.get('ticker')}) with sentiment {llm_data.get('sentiment')}
            
            User Query Context: "{state.get('query', '')}"
            
            Task:
            1. Identify the PRIMARY company this news is about.
            2. If User Query mentions a specific company, prioritize that if it appears in the text.
            3. Verify the Ticker.
            4. Determine final Sentiment.
            
            Return the consensus.
            """
            
            consensus = await structured_llm_judge.ainvoke(reflection_prompt)
            consensus_data = consensus.model_dump()
            
            # Use consensus data
            company_name = consensus_data.get('company')
            llm_ticker = consensus_data.get('ticker')
            
            # Final ticker check
            resolved_ticker = resolve_ticker(company_name, llm_ticker)
            
            # Fetch stock price
            current_price = "N/A"
            if resolved_ticker:
                try:
                    current_price = await asyncio.to_thread(get_current_stock_price.invoke, resolved_ticker)
                except Exception as price_error:
                    print(f"   ! Price fetch failed for {resolved_ticker}: {price_error}")
                    current_price = "N/A"

            # Build enriched data
            article_with_meta = {
                **article,
                "company": company_name,
                "ticker": llm_ticker,
                "sentiment": consensus_data.get('sentiment'),
                "summary": consensus_data.get('summary'),
                "resolved_ticker": resolved_ticker,
                "current_price": current_price,
                "spacy_entities": spacy_entities,
                "stock_impacts": stock_impacts
            }
            
            # Log analysis
            print(f"   - [Judge] Consensus: {company_name} ({resolved_ticker}) | Sentiment: {consensus_data.get('sentiment')}")
            
            
            return article_with_meta

        except Exception as e:
            print(f"   ! Failed to parse article: {e}")
            return None

    # Process articles in parallel
    results = await asyncio.gather(*(process_article(a) for a in unique_articles))
    
    # Filter failures
    processed_data = [r for r in results if r is not None]

    return {"processed_data": processed_data}


def storage_agent(state: NewsState):
    """
    Store articles in Postgres + ChromaDB.
    """
    processed_data = state.get('processed_data', [])
    print(f"\n[4] Storing {len(processed_data)} articles...")
    
    if not db_manager:
        print("⚠️ Database not available, skipping persistence")
        return state
    
    stored_count = 0
    for article_data in processed_data:
        try:
            # Generate embedding
            content = f"{article_data.get('title', '')} {article_data.get('content', '')}"
            embedding = embedding_model.encode(content).tolist()
            
            # Store in SQL and ChromaDB
            article_id = db_manager.store_article({
                'title': article_data.get('title', ''),
                'content': article_data.get('content', ''),
                'url': article_data.get('url'),
                'source': article_data.get('source', 'web'),
                'published_date': article_data.get('published_date')
            }, embedding)
            
            # Store entities
            spacy_entities = article_data.get('spacy_entities', {})
            all_entities = []
            for entity_type in ['companies', 'sectors', 'regulators', 'people', 'events']:
                for entity in spacy_entities.get(entity_type, []):
                    all_entities.append({
                        'type': entity_type.rstrip('s'),  # singular form
                        'name': entity.get('name', ''),
                        'confidence': entity.get('confidence', 1.0)
                    })
            
            if all_entities:
                db_manager.store_entities(article_id, all_entities)
            
            # Store stock impacts
            stock_impacts = article_data.get('stock_impacts', [])
            if stock_impacts:
                db_manager.store_stock_impacts(article_id, stock_impacts)
            
            stored_count += 1
            print(f"   ✓ Stored article {article_id} with {len(all_entities)} entities and {len(stock_impacts)} impacts")
            
        except Exception as e:
            print(f"   ! Failed to store article: {e}")
            continue
    
    print(f"\n✅ Successfully stored {stored_count}/{len(processed_data)} articles to database")
    return state

def final_response_agent(state: NewsState):
    print(f"\n[5] Generating final response to user query...")
    processed_data = state["processed_data"]

    if not processed_data:
        response = "Sorry, boss. Couldn't find or process enough unique news articles to give a solid investment opinion. Maybe try a different query?"
        return {"response": response}

    # Format data for LLM
    data_summary = []
    for item in processed_data:
        data_summary.append({
            "Company": item.get("company", "N/A"),
            "Sentiment": item.get("sentiment", "N/A"),
            "Summary": item.get("summary", "N/A"),
            "Current Price": item.get("current_price", "N/A")
        })

    # Synthesize investment advice
    data_string = json.dumps(data_summary, indent=2)

    prompt = f"""
    You are an exceptional financial analyst talking to an investor.

    ORIGINAL USER QUERY: "{state['query']}"

    HERE IS THE NEWS DATA YOU HAVE PROCESSED:
    {data_string}

    Analyze the gathered sentiments and summaries. State the overall sentiment for the entities mentioned. Based ONLY on this news data, answer the user's question.
    """

    try:
        response_obj = llm.invoke(prompt)
        final_response = response_obj.content
        print("✅ Response generated.")

    except Exception as e:
        final_response = f"Ugh, my brain lagged while trying to summarize the data. Error: {e}"

    return {"response": final_response}

async def build_graph(initial_query_output):
    """Build and run the graph."""
    workflow = StateGraph(NewsState)

    # Define Nodes
    workflow.add_node("ingestion", news_ingestion_agent)
    workflow.add_node("deduplication", deduplication_agent)
    workflow.add_node("translation", translation_agent)  # NEW NODE
    workflow.add_node("extract_entities", entity_agent)
    workflow.add_node("storage", storage_agent)
    workflow.add_node("response_gen", final_response_agent)

    # Set Edges
    # Skip query prep for simplicity
    # For a real graph, you'd add a "prep" node.
    workflow.set_entry_point("ingestion")
    workflow.add_conditional_edges(
        "ingestion",
        check_if_articles_found,
        {
            "stop": "response_gen",
            "continue": "deduplication"
        }
    )

    workflow.add_edge("deduplication", "translation") # Modified edge
    workflow.add_edge("translation", "extract_entities") # New edge
    workflow.add_edge("extract_entities", "storage")
    workflow.add_edge("storage", "response_gen")
    workflow.add_edge("response_gen", END)

    # Compile graph
    app = workflow.compile()

    # Run graph
    initial_state = prepare_query(initial_query_output)

    print("\n--- Running the LangGraph Workflow ---")
    final_state = await app.ainvoke(initial_state)
    print("--- Workflow Finished ---")

    # Debug: Check results
    print(f"\n✅ Total articles fetched: {len(final_state.get('raw_articles', []))}")
    # print(final_state.get('raw_articles', [])[0]['content'][:100] + "...") # Print a snippet

    return final_state


# Execution

async def main():
    """Main entry point."""
    structured_llm = llm.with_structured_output(SearchQuery)
    output = await structured_llm.ainvoke("Latest stock market news for Reliance Industries and its competitors. Let me know if its investable?")

    result = await build_graph(output)
    print("\n--- Final Output Sample ---")
    # print(result)
    if result['processed_data']:
        print(json.dumps(result['processed_data'][0], indent=2))
    
    # Print final response
    print("\n" + "="*80)
    print("📊 FINAL INVESTMENT ADVICE:")
    print("="*80)
    print(result.get('response', 'No response generated'))

if __name__ == "__main__":
    asyncio.run(main())