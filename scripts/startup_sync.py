import requests
import json
from datetime import datetime
import os
import time

# Configuration
NEWS_API_KEY = "f0db9525dc0a4cc785aa352694636d4f"
BACKEND_URL = "http://127.0.0.1:8005/ingest"
QUERY = 'pharmaceutical OR "FDA approval" OR "drug launch" OR "clinical trial" OR "label update" OR "drug price" OR "pharma merger" OR "biotech acquisition" OR "corporate partnership" OR "quarterly results" OR "earnings report"'

def trigger_sync():
    print(f"[{datetime.now().isoformat()}] Fetching latest Medical & Pharma news...")
    url = f"https://newsapi.org/v2/everything?q={QUERY}&apiKey={NEWS_API_KEY}&sortBy=relevancy&pageSize=20"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            articles = data.get("articles", [])
            batch_items = []
            for a in articles[:10]: # Increased to 10 for better coverage
                batch_items.append({
                    "title": a["title"],
                    "text": f"{a.get('description', '')} {a.get('content', '')}",
                    "source": a["source"]["name"],
                    "date": a["publishedAt"]
                })
            
            if batch_items:
                payload = {"items": batch_items}
                print(f"Pushing batch of {len(batch_items)} articles to {BACKEND_URL}...")
                try:
                    res = requests.post(BACKEND_URL, json=payload, timeout=10)
                    print(f"  Result: {res.status_code} - {res.text}")
                except Exception as e:
                    print(f"  Failed to push batch: {e}")
                
            print("Startup Sync Completed.")
        else:
            print(f"Failed to fetch news: {response.status_code}")
    except Exception as e:
        print(f"Sync failed: {e}")

if __name__ == "__main__":
    trigger_sync()
