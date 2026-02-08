from typing import List, Dict, Any
import json
from backend.database.db_manager import db_manager

def retrieve_context(query: str, k: int = 10) -> str:
    """
    Retrieves relevant grounded documents from SQLite.
    Includes 'Discovery Mode' for broad queries or empty matches.
    """
    query_terms = query.lower().split()
    if not query_terms: return ""

    # 1. Broad Discovery Check: If query is very general, skip specific keywords and get latest
    DISCOVERY_KEYWORDS = {"latest", "recent", "new", "news", "updates", "summary", "everything", "signals"}
    is_discovery = any(term in DISCOVERY_KEYWORDS for term in query_terms)

    matched_signals = []
    if not is_discovery:
        # Try specific keyword search
        matched_signals = db_manager.search_signals_by_text(query_terms, limit=k)
    
    # 2. Fallback: If nothing matched OR it's a discovery query, get the absolute latest signals
    if not matched_signals:
        print(f"DEBUG: Discovery/Fallback mode triggered for: {query}")
        matched_signals = db_manager.get_all_signals(limit=k)
    
    if not matched_signals:
        return ""

    context = ""
    for art in matched_signals:
        # Reconstruct format expected by LLM
        entities = {}
        if art.get("entities"):
            try:
                entities = json.loads(art["entities"])
            except: pass
            
        context += f"### ARTICLE: {art['article_title']}\n"
        context += f"Date: {art['article_date']} | Category: {art['category']}\n"
        context += f"Entities: {json.dumps(entities)}\n"
        context += f"Content: {art['text_snippet']}\n\n"
    
    return context.strip()
