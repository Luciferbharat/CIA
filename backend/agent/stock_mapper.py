from backend.utils.ai_client import ai_client
import json
import os

class StockMapper:
    """
    Uses LLM to map drug brands to parent pharmaceutical companies and stock tickers.
    """
    
    def __init__(self):
        self.cache_file = "data/stock_mappings_cache.json"
        self.cache = self._load_cache()
    
    def _load_cache(self):
        """Load cached mappings from disk."""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_cache(self):
        """Save cache to disk."""
        try:
            os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
            with open(self.cache_file, 'w') as f:
                json.dump(self.cache, f, indent=2)
        except Exception as e:
            print(f"DEBUG: Failed to save stock cache: {e}")
    
    def get_company_and_ticker(self, brand_name: str) -> dict:
        """
        Returns the parent company and stock ticker for a given drug brand.
        Uses LLM global knowledge to identify the mapping.
        """
        # Check cache first
        if brand_name in self.cache:
            print(f"DEBUG: Using cached mapping for {brand_name}")
            return self.cache[brand_name]
        
        prompt = f"""
        Pharmaceutical brand: {brand_name}
        
        Respond with JSON only:
        {{
            "company": "Parent Company Name",
            "ticker": "STOCK_SYMBOL"
        }}
        
        If unknown, return: {{"company": "Unknown", "ticker": null}}
        """
        
        try:
            print(f"DEBUG: Calling LLM to map {brand_name}...")
            response = ai_client.complete(prompt, max_tokens=100, temperature=0.0)
            # Extract JSON from response
            content = response.strip()
            if "{" in content and "}" in content:
                content = content[content.find("{"):content.rfind("}")+1]
            
            data = json.loads(content)
            data["exchange"] = "US"  # Default to US market
            
            # Cache the result
            self.cache[brand_name] = data
            self._save_cache()
            
            print(f"DEBUG: Mapped {brand_name} → {data['company']} ({data['ticker']})")
            return data
        except Exception as e:
            print(f"DEBUG: Stock mapping failed for {brand_name}: {e}")
            return {"company": "Unknown", "ticker": None, "exchange": None}

stock_mapper = StockMapper()
