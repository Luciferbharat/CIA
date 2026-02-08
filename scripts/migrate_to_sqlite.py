import os
import json
import sqlite3
from datetime import datetime
from backend.database.db_manager import db_manager
from backend.config import config

def migrate():
    print("Starting Migration from JSON to SQLite...")
    signals_dir = os.path.join(config.DATA_DIR, "signals")
    categories = ["launch", "regulatory", "clinical", "pricing", "corporate", "general_news"]
    
    total_migrated = 0
    for cat in categories:
        cat_path = os.path.join(signals_dir, cat)
        if not os.path.exists(cat_path):
            continue
            
        print(f"Migrating category: {cat}...")
        files = [f for f in os.listdir(cat_path) if f.endswith(".json")]
        for file in files:
            file_path = os.path.join(cat_path, file)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data_list = json.load(f)
                    if isinstance(data_list, list):
                        for item in data_list:
                            entities = item.get("entities", {})
                            db_manager.insert_signal(
                                title=item.get("article_title"),
                                date=item.get("article_date"),
                                category=cat.upper(),
                                entities=entities,
                                text_snippet=item.get("text_snippet", ""),
                                raw_metadata=item
                            )
                            total_migrated += 1
            except Exception as e:
                print(f"  Error migrating {file_path}: {e}")

    # Migrate alerts if alerts.json exists
    alerts_file = os.path.join(config.DATA_DIR, "alerts.json")
    if os.path.exists(alerts_file):
        print("Migrating Alerts...")
        try:
            with open(alerts_file, 'r') as f:
                alerts = json.load(f)
                for a in alerts:
                    db_manager.insert_alert(
                        title=a.get("title"),
                        description=a.get("summary"),
                        severity=a.get("severity"),
                        alert_type="Legacy Alert",
                        entities=a.get("entities", {})
                    )
        except Exception as e:
            print(f"  Error migrating alerts: {e}")

    # Migrate Brand Memory
    memory_file = os.path.join(config.DATA_DIR, "insights", "brand_memory.json")
    if os.path.exists(memory_file):
        print("Migrating Brand Memory...")
        try:
            with open(memory_file, 'r') as f:
                mem = json.load(f)
                for brand, data in mem.items():
                    db_manager.update_brand_memory(
                        brand=brand,
                        history=data.get("history", []),
                        last_active=data.get("last_active", ""),
                        sentiment_trend=data.get("sentiment_trend", [])
                    )
        except Exception as e:
            print(f"  Error migrating brand memory: {e}")

    # Migrate Competitor Graph
    graph_file = os.path.join(config.DATA_DIR, "insights", "competitor_graph.json")
    if os.path.exists(graph_file):
        print("Migrating Competitor Graph...")
        try:
            with open(graph_file, 'r') as f:
                graph = json.load(f)
                for pair_key, data in graph.items():
                    db_manager.update_competitor_relationship(
                        pair_key=pair_key,
                        competing_areas=data.get("competing_areas", []),
                        intensity=data.get("intensity", 0)
                    )
        except Exception as e:
            print(f"  Error migrating competitor graph: {e}")

    print(f"Migration Complete. Total Signals Migrated: {total_migrated}")

if __name__ == "__main__":
    migrate()
