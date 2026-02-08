from datetime import datetime
from backend.config import config
from backend.rag.retriever import retrieve_context
from backend.rag.prompts import INSIGHT_PROMPT
from backend.utils.ai_client import ai_client

class InsightEngine:
    def __init__(self):
        self.cache = {} # Simple in-memory cache

    def _get_cache_key(self, query: str) -> str:
        # Normalize query for caching
        return query.strip().lower()

    def generate_insight(self, query: str) -> str:
        """
        Generates structured business insights with caching for speed.
        """
        cache_key = self._get_cache_key(query)
        if cache_key in self.cache:
            # Check if it was generated in the last 15 minutes
            cached_data, timestamp = self.cache[cache_key]
            if (datetime.now() - timestamp).seconds < 900:
                print(f"DEBUG: Returning cached insight for: {query}", flush=True)
                return cached_data

        context = retrieve_context(query)
        
        if context:
            prompt = INSIGHT_PROMPT.format(context=context, query=query)
        else:
            prompt = f"""
            You are a Pharma Market Intelligence Agent. 
            The user asked: '{query}'. 
            No specific data was found in my local signals. 
            Answer based on your internal knowledge or general pharmaceutical landscape if appropriate, but prefix your answer with "GENERAL PHARMA KNOWLEDGE (Not from Signals):".
            """
        
        try:
            result = ai_client.complete(prompt)
            if result:
                # Store in cache
                self.cache[cache_key] = (result, datetime.now())
                return result
            return "No response from AI."
        except Exception as e:
            if "429" in str(e):
                return "The Brain is resting for a moment (Rate Limit). Please try again in 10 seconds!"
            return f"Error: {str(e)[:100]}"

insight_engine = InsightEngine()
