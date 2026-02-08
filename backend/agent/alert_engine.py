from typing import Dict, Any
from backend.processing.sentiment import analyze_sentiment
from backend.database.db_manager import db_manager

class AlertEngine:
    def process_news(self, news_item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Determines the severity of a news item and generates an alert if necessary.
        """
        text = news_item.get("text", "")
        sentiment = analyze_sentiment(text)
        
        # Enhanced severity heuristic
        severity = "Low"
        text_lower = text.lower()
        
        if sentiment == "Negative":
            if any(kw in text_lower for kw in ["recall", "lawsuit", "failure", "rejection"]):
                severity = "High"
            elif any(kw in text_lower for kw in ["delay", "warning", "decline"]):
                severity = "Medium"
        elif sentiment == "Positive":
            if any(kw in text_lower for kw in ["approval", "breakthrough", "acquisition", "merger"]):
                severity = "High"
            elif any(kw in text_lower for kw in ["partnership", "collaboration", "positive results", "launch"]):
                severity = "Medium"
        
        # Corporate specific overrides
        if any(kw in text_lower for kw in ["merger", "acquired", "acquisition"]):
            severity = "High"
            
        alert_data = {
            "is_alert": severity in ["Medium", "High"],
            "severity": severity,
            "title": news_item.get("title", "Market Update"),
            "summary": text[:200] + "..." if len(text) > 200 else text,
            "entities": news_item.get("entities", {})
        }

        if alert_data["is_alert"]:
            db_manager.insert_alert(
                title=alert_data["title"],
                description=alert_data["summary"],
                severity=alert_data["severity"],
                alert_type="Market Signal",
                entities=alert_data["entities"]
            )
            print(f"  ALERT SAVED TO DB: {alert_data['title'][:30]}...", flush=True)

        return alert_data

alert_engine = AlertEngine()
