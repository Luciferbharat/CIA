from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from backend.agent.insight_engine import insight_engine
from backend.agent.analytics_engine import analytics_engine
from backend.config import config
from backend.vectorstore.vectordb import vectordb
import os
import json

router = APIRouter()

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    insight: str

# Expanded Pharma keywords for domain restriction
PHARMA_KEYWORDS = [
    "drug", "pharma", "medicine", "clinical", "trial", "diagnosis", "disease", "therapy", 
    "fda", "hospital", "patient", "paracetamol", "aspirin", "ibuprofen", "vaccine", "vacine",
    "oncology", "diabetes", "cardiac", "statin", "insulin", "biotech", "treatment",
    "medication", "pharmacy", "doctor", "health", "care", "wellness", "prescription",
    "med", "pill", "tablet", "capsule", "injection", "dose", "covid", "corona", "virus"
]

def is_pharma_related(text: str) -> bool:
    # Relaxed to allow all questions as per user request
    return True

@router.post("/", response_model=QueryResponse)
async def query_agent(request: QueryRequest):
    """
    Queries the AI agent for market insights based on RAG.
    Includes domain restriction check.
    """
    if not is_pharma_related(request.query):
        return QueryResponse(insight="I don't know your details. I am a specialized Pharma Market Intelligence Agent. Please ask me questions related to drugs, clinical trials, or pharmaceutical market trends.")

    try:
        insight = insight_engine.generate_insight(request.query)
        return QueryResponse(insight=insight)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
async def status():
    return {"status": "ready"}

from backend.database.db_manager import db_manager

@router.get("/alerts")
async def get_alerts():
    """Retrieves persisted market alerts from SQLite."""
    raw_alerts = db_manager.get_alerts(limit=50)
    for a in raw_alerts:
        if a.get("entities") and isinstance(a["entities"], str):
            try:
                a["entities"] = json.loads(a["entities"])
            except: pass
    return raw_alerts

@router.get("/trends")
async def get_trends():
    """Retrieves trend data based on brand mentions in SQLite signals."""
    # Simple logic: count mentions of common pharma brands using SQL
    BRANDS = ["Pfizer", "Roche", "Novartis", "Merck", "Moderna", "AstraZeneca", "PharmaCorp"]
    brand_counts = db_manager.count_brand_mentions(BRANDS)
    total_signals = db_manager.get_all_signals_count()
                
    return {
        "brand_mentions": brand_counts,
        "total_signals": total_signals
    }

@router.get("/analytics")
async def get_analytics():
    """Retrieves synthesized market analytics."""
    return analytics_engine.get_market_analytics()

@router.get("/momentum")
async def get_momentum():
    """Retrieves brand momentum time-series data."""
    return analytics_engine.get_brand_momentum()

@router.get("/stocks")
async def get_stock_comparison(brands: str):
    """
    Fetches real-time stock market data for pharmaceutical companies.
    Uses LLM to map drug brands to parent companies and stock tickers.
    
    Query param: brands (comma-separated brand names, e.g., "Pfizer,Novo Nordisk")
    """
    try:
        import yfinance as yf
        from backend.agent.stock_mapper import stock_mapper
        from datetime import datetime, timedelta
        
        brand_list = [b.strip() for b in brands.split(",")]
        stock_data = []
        
        for brand in brand_list:
            # Use LLM to get company and ticker
            mapping = stock_mapper.get_company_and_ticker(brand)
            
            if mapping["ticker"]:
                try:
                    # Fetch last 30 days of stock data
                    ticker = yf.Ticker(mapping["ticker"])
                    hist = ticker.history(period="1mo")
                    
                    if not hist.empty:
                        stock_data.append({
                            "brand": brand,
                            "company": mapping["company"],
                            "ticker": mapping["ticker"],
                            "prices": [
                                {
                                    "date": str(date.date()),
                                    "close": float(row["Close"])
                                }
                                for date, row in hist.iterrows()
                            ]
                        })
                except Exception as e:
                    print(f"DEBUG: Failed to fetch stock for {mapping['ticker']}: {e}")
        
        return stock_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stock fetch failed: {str(e)}")

@router.get("/stocks/live")
async def get_live_stock_data(brands: str):
    """
    Fetches LIVE intraday stock data with real-time metrics.
    Returns: current price, % change, High, Low, Volume, and intraday graph data.
    
    Query param: brands (comma-separated brand names)
    """
    try:
        import yfinance as yf
        from backend.agent.stock_mapper import stock_mapper
        from datetime import datetime
        
        brand_list = [b.strip() for b in brands.split(",")]
        live_data = []
        
        for brand in brand_list:
            mapping = stock_mapper.get_company_and_ticker(brand)
            
            if mapping["ticker"]:
                try:
                    ticker_obj = yf.Ticker(mapping["ticker"])
                    
                    # Get intraday data (1-day, 1-minute intervals)
                    intraday = ticker_obj.history(period="1d", interval="1m")
                    
                    # Get current info
                    info = ticker_obj.info
                    
                    if not intraday.empty:
                        current_price = float(intraday['Close'].iloc[-1])
                        prev_close = info.get('previousClose', current_price)
                        
                        # Calculate live metrics
                        change = current_price - prev_close
                        change_pct = (change / prev_close) * 100 if prev_close else 0
                        
                        day_high = float(intraday['High'].max())
                        day_low = float(intraday['Low'].min())
                        volume = int(intraday['Volume'].sum())
                        
                        live_data.append({
                            "brand": brand,
                            "company": mapping["company"],
                            "ticker": mapping["ticker"],
                            "current_price": round(current_price, 2),
                            "change": round(change, 2),
                            "change_percent": round(change_pct, 2),
                            "day_high": round(day_high, 2),
                            "day_low": round(day_low, 2),
                            "volume": volume,
                            "prev_close": round(prev_close, 2),
                            "intraday_data": [
                                {
                                    "time": str(idx.time()),
                                    "price": float(row["Close"]),
                                    "volume": int(row["Volume"])
                                }
                                for idx, row in intraday.iterrows()
                            ],
                            "last_updated": datetime.now().strftime("%I:%M %p")
                        })
                except Exception as e:
                    print(f"DEBUG: Failed to fetch live data for {mapping['ticker']}: {e}")
        
        return live_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Live stock fetch failed: {str(e)}")
