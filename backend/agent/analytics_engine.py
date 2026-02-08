from datetime import datetime, timedelta
import json
import pandas as pd
from backend.database.db_manager import db_manager

class AnalyticsEngine:
    def __init__(self, signals_dir="data/signals"):
        self.signals_dir = signals_dir
        self.cache = {} # Cache for pre-calculated results

    def _get_from_cache(self, key):
        if key in self.cache:
            result, timestamp = self.cache[key]
            if (datetime.now() - timestamp).seconds < 300: # 5 min cache
                return result
        return None

    def _save_to_cache(self, key, result):
        self.cache[key] = (result, datetime.now())

    def _load_all_signals(self):
        """
        Loads all signals from SQLite.
        """
        raw_signals = db_manager.get_all_signals(limit=1000)
        processed_signals = []
        
        for s in raw_signals:
            # Parse JSON strings from SQLite
            entities = {}
            if s.get("entities"):
                try:
                    entities = json.loads(s["entities"])
                except: pass
            
            # Reconstruct the format expected by the engine
            processed = {
                "article_title": s["article_title"],
                "article_date": s["article_date"],
                "category": s["category"],
                "entities": entities,
                "text_snippet": s["text_snippet"],
                "signals": [s["category"]] # Database stores primary category
            }
            processed_signals.append(processed)
            
        return processed_signals

    def get_market_analytics(self):
        """
        Scans SQLite and aggregates high-value metrics for visualization.
        """
        cached = self._get_from_cache("market_analytics")
        if cached: return cached

        all_signals = self._load_all_signals()
        if not all_signals:
            return {"price_trends": [], "competitive_edge": [], "total_signals": 0}

        df = pd.DataFrame(all_signals)
        
        # 1. Profit/Loss & Pricing Analysis
        pricing_data = []
        for _, row in df.iterrows():
            entities = row.get("entities", {})
            if not entities: continue
            
            unit_price = entities.get("unit_price")
            brand = entities.get("brands", ["Unknown"])[0]
            
            if unit_price:
                price_val = 0.0
                try:
                    price_val = float(''.join(c for c in str(unit_price) if c.isdigit() or c =='.'))
                except: pass
                
                pricing_data.append({
                    "brand": brand,
                    "title": row["article_title"],
                    "price": price_val,
                    "date": row["article_date"]
                })

        # 2. Competitive Advantage
        brand_stats = {}
        for _, row in df.iterrows():
            entities = row.get("entities", {})
            if not entities: continue
            brands = entities.get("brands", [])
            signals = row.get("signals", [])
            
            for brand in brands:
                if brand not in brand_stats:
                    brand_stats[brand] = {"advantage": 0, "disadvantage": 0, "launches": 0}
                
                if any(s in ["LAUNCH", "REGULATORY"] for s in signals):
                    brand_stats[brand]["advantage"] += 1
                if "LAUNCH" in signals:
                    brand_stats[brand]["launches"] += 1
                
                text = row.get("text_snippet", "").lower()
                if any(kw in text for kw in ["failure", "delay", "rejection", "recall"]):
                    brand_stats[brand]["disadvantage"] += 1

        competitive_edge = [
            {"brand": k, "advantage": v["advantage"], "disadvantage": v["disadvantage"], "launches": v["launches"]}
            for k, v in brand_stats.items()
        ]

        result = {
            "price_trends": pricing_data,
            "competitive_edge": competitive_edge,
            "total_signals": len(all_signals)
        }
        self._save_to_cache("market_analytics", result)
        return result

    def get_brand_momentum(self):
        """
        Calculates time-series momentum for brands based on signal volume and importance.
        """
        cached = self._get_from_cache("brand_momentum")
        if cached: return cached

        all_signals = self._load_all_signals()
        if not all_signals:
            return {}

        df = pd.DataFrame(all_signals)
        df['date'] = pd.to_datetime(df['article_date'], errors='coerce')
        df = df.dropna(subset=['date'])

        # Weighting for importance
        weights = {
            "LAUNCH": 10,
            "REGULATORY": 8,
            "CLINICAL": 5,
            "PRICING": 4,
            "CORPORATE": 3,
            "GENERAL_NEWS": 1
        }

        momentum_series = []
        for _, row in df.iterrows():
            brands = row.get("entities", {}).get("brands", ["Unknown"])
            signals = row.get("signals", ["GENERAL_NEWS"])
            
            score = sum(weights.get(s, 1) for s in signals)
            
            for brand in brands:
                momentum_series.append({
                    "date": row["date"].strftime("%Y-%m-%d"),
                    "brand": brand,
                    "score": score
                })

        m_df = pd.DataFrame(momentum_series)
        # Group by date and brand to get daily momentum
        daily_momentum = m_df.groupby(['date', 'brand'])['score'].sum().reset_index()
        
        result = daily_momentum.to_dict(orient="records")
        self._save_to_cache("brand_momentum", result)
        return result

analytics_engine = AnalyticsEngine()
