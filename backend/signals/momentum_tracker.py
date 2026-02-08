import json
from datetime import datetime
from backend.database.db_manager import db_manager

class MomentumTracker:
    def __init__(self, signals_dir="data/signals"):
        self.signals_dir = signals_dir

    def get_weekly_momentum(self):
        """
        Analyzes the last 7 days of signals from SQLite to detect spikes in brand mentions.
        """
        # 1. Get recent signals from DB
        recent_signals = db_manager.get_recent_activity(days=7)
        mention_counts = {}
        
        for s in recent_signals:
            # Parse entities to get brands
            entities = {}
            if s.get("entities"):
                try:
                    entities = json.loads(s["entities"])
                except: pass
            
            brands = entities.get("brands", [])
            for brand in brands:
                mention_counts[brand] = mention_counts.get(brand, 0) + 1
        
        # Determine spikes (simple logic: more than 2 mentions in a week)
        spikes = [brand for brand, count in mention_counts.items() if count >= 2]
        
        return {
            "mention_counts": mention_counts,
            "spikes": spikes,
            "report_date": datetime.now().isoformat()
        }

momentum_tracker = MomentumTracker()
