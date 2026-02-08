import json
import os
import time
from backend.utils.ai_client import ai_client

class EntityExtractor:
    def __init__(self):
        pass

    def extract_entities(self, text: str) -> dict:
        """
        Uses OpenRouter to extract pharma entities.
        """
        prompt = f"""
        Extract pharmaceutical entities and granular metrics from the following text:
        - drugs: List of medication names
        - brands: List of pharmaceutical company names
        - therapy_areas: List of diseases or medical fields
        - unit_price: The price per pill/dose if mentioned (provide as string, e.g., "$50 per pill")
        - launch_details: Specific date and time of market entry if mentioned
        - production_stats: Units produced, manufacturing targets, or capacity mentions
        
        Return the result ONLY as a valid JSON object.
        
        Text: {text[:2000]}
        """
        
        default_entities = {
            "drugs": [], 
            "brands": [], 
            "therapy_areas": [],
            "unit_price": None,
            "launch_details": None,
            "production_stats": None
        }
        
        try:
            res_text = ai_client.complete(prompt)
            clean_response = res_text.replace("```json", "").replace("```", "").strip()
            # Robust extraction: find JSON block
            if "{" in clean_response and "}" in clean_response:
                clean_response = clean_response[clean_response.find("{"):clean_response.rfind("}")+1]
            
            return json.loads(clean_response)
        except Exception as e:
            print(f"DEBUG: OpenRouter Entity Extraction failed: {e}")
                
        return default_entities

extractor = EntityExtractor()

def extract_entities(text: str) -> dict:
    return extractor.extract_entities(text)
