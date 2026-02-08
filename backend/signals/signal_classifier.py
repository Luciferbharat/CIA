import json
import os
import time
import re
from datetime import datetime
from dotenv import load_dotenv
from backend.database.db_manager import db_manager
from backend.utils.ai_client import ai_client

class SignalClassifier:
    def __init__(self, signals_dir="data/signals"):
        self.signals_dir = signals_dir
        os.makedirs(self.signals_dir, exist_ok=True)
        
        self.categories = ["LAUNCH", "REGULATORY", "CLINICAL", "PRICING", "CORPORATE", "GENERAL_NEWS"]
        for cat in self.categories:
            os.makedirs(os.path.join(self.signals_dir, cat.lower()), exist_ok=True)

    def rule_based_classification(self, text):
        """
        Robust Keyword-based classification used as a safety net.
        """
        text = text.upper()
        found_signals = []
        
        rules = {
            "LAUNCH": [r"LAUNCH", r"MARKET ENTRY", r"ROLLOUT", r"COMMERCIALIZATION", r"AVAILABLE NOW", r"NEW DRUG", r"FIRST PATIENT"],
            "REGULATORY": [r"FDA", r"EMA", r"APPROVAL", r"REJECTION", r"CLEARANCE", r"DRUG LABEL", r"REGULATORY", r"NHS"],
            "CLINICAL": [r"PHASE I", r"PHASE II", r"PHASE III", r"CLINICAL TRIAL", r"STUDY RESULTS", r"EFFICACY", r"Pivotal", r"ENDPOINT"],
            "PRICING": [r"UNIT PRICE", r"LIST PRICE", r"USD", r"COST PER", r"PRICE HIKE", r"WHOLESALE", r"PRICING"],
            "CORPORATE": [r"MERGER", r"ACQUISITION", r"PARTNERSHIP", r"CEO", r"QUARTERLY RESULTS", r"REVENUE", r"FISCAL"]
        }
        
        for category, keywords in rules.items():
            if any(re.search(word, text) for word in keywords):
                found_signals.append(category)
        
        return found_signals

    def process_article_with_ai(self, text):
        """
        AI Classification with retries via OpenRouter.
        """
        prompt = f"""
        Analyze the article below and categorize it.
        CRITICAL: If the article is NOT about pharmaceutical drugs, medical trials, or healthcare companies, return ["NOT_PHARMA"].
        
        - LAUNCH: Specifically for the start of commercial sales or rollout of a new drug/treatment.
        - REGULATORY: FDA/EMA/Regulatory body approvals, rejections, submissions, or labeling changes.
        - CLINICAL: Results from Phase 1, 2, or 3 trials, or milestone updates for clinical research.
        - PRICING: Specific mentions of drug costs, list prices, wholesale prices, or price changes.
        - CORPORATE: M&A, partnerships, CEO/Leadership changes, or financial earnings reports.
        - GENERAL_NEWS: Medical/Pharma news that doesn't fit specific signals.
        - NOT_PHARMA: Default for tech, stock generic news, politics, or non-medical topics.

        EXTRACT ENTITIES: drugs, brands, therapy_areas, etc.
        Return ONLY a JSON object:
        {{
            "categories": ["CATEGORY_NAME"],
            "entities": {{ ... }}
        }}

        Text: {text[:2000]}
        """
        
        try:
            print(f"DEBUG: Calling OpenRouter for classification...", flush=True)
            res_text = ai_client.complete(prompt)
            print(f"DEBUG: AI Raw Response: {res_text[:200]}...", flush=True)
            
            # Robust extraction: find JSON block (between first { and last })
            content = res_text.strip()
            if "{" in content and "}" in content:
                content = content[content.find("{"):content.rfind("}")+1]
            
            content = content.replace("```json", "").replace("```", "").strip()
            data = json.loads(content)
            
            # Normalize keys
            entities = data.get("entities", {})
            if "brand" in entities and "brands" not in entities:
                entities["brands"] = [entities["brand"]] if isinstance(entities["brand"], str) else entities["brand"]
            
            signals = [s.strip().upper() for s in data.get("categories", []) if s.strip().upper() in self.categories]
            if not signals: signals = ["GENERAL_NEWS"]
            
            return signals, entities
        except Exception as e:
            print(f"DEBUG: OpenRouter classification failed: {e}", flush=True)
        
        # KEYWORD FALLBACK
        print("DEBUG: Using Keyword Fallback for classification.")
        signals = self.rule_based_classification(text)
        if not signals: signals = ["GENERAL_NEWS"]
        return signals, {}
        
        # KEYWORD FALLBACK
        print("DEBUG: Using Keyword Fallback for classification.")
        signals = self.rule_based_classification(text)
        if not signals: signals = ["GENERAL_NEWS"]
        return signals, {}

    def process_article(self, metadata):
        """
        Entry point for article processing and folder-based storage.
        """
        text = metadata.get("text", "")
        title = metadata.get("title", "")
        
        print(f"DEBUG: Classifying article: {title[:50]}...")
        signals, entities = self.process_article_with_ai(f"{title} {text}")
        metadata["entities"] = entities
        
        if "NOT_PHARMA" in signals:
            print(f"  SKIPPING: Article identified as Non-Pharma context.", flush=True)
            return ["NOT_PHARMA"]

        signal_data = {
            "timestamp": datetime.now().isoformat(),
            "article_title": title,
            "article_date": metadata.get("date"),
            "signals": signals,
            "entities": entities,
            "text_snippet": text[:500]
        }
        
        day_str = datetime.now().strftime("%Y-%m-%d")
        
        for signal in signals:
            if signal not in self.categories and signal != "NOT_PHARMA": continue
            
            # 1. Save to SQLite (New architecture)
            db_manager.insert_signal(
                title=title,
                date=metadata.get("date"),
                category=signal,
                entities=entities,
                text_snippet=text[:500],
                raw_metadata=metadata
            )
            print(f"  SAVED TO DB: {signal}", flush=True)

            # 2. Legacy JSON backup
            if signal == "NOT_PHARMA": continue
            category_dir = os.path.join(self.signals_dir, signal.lower())
            daily_file = os.path.join(category_dir, f"{day_str}.json")
            
            existing = []
            if os.path.exists(daily_file):
                try:
                    with open(daily_file, "r") as f:
                        existing = json.load(f)
                except: pass
            
            existing.append(signal_data)
            with open(daily_file, "w") as f:
                json.dump(existing, f, indent=4)
            print(f"  SAVED TO FILE: {signal.lower()}", flush=True)
                
        return signals

signal_classifier = SignalClassifier()
