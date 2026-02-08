from datetime import datetime
from backend.database.db_manager import db_manager

class BrandMemory:
    def update_brand(self, brand_name, signal, sentiment=0):
        # Load existing from DB
        mem = db_manager.get_brand_memory(brand_name)
        if not mem:
            mem = {
                "history": [],
                "last_active": "",
                "sentiment_trend": []
            }
        
        entry = {
            "date": datetime.now().isoformat(),
            "signal": signal,
            "sentiment": sentiment
        }
        
        mem["history"].append(entry)
        mem["history"] = mem["history"][-50:] # Keep last 50
        
        sentiment_trend = mem.get("sentiment_trend", [])
        sentiment_trend.append(sentiment)
        sentiment_trend = sentiment_trend[-50:]

        db_manager.update_brand_memory(
            brand=brand_name,
            history=mem["history"],
            last_active=entry["date"],
            sentiment_trend=sentiment_trend
        )

    def get_brand_summary(self, brand_name):
        return db_manager.get_brand_memory(brand_name)

brand_memory = BrandMemory()
