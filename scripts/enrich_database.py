import sqlite3
import json
import os
import time
from backend.signals.signal_classifier import signal_classifier
from backend.database.db_manager import db_manager

def enrich():
    print("Starting Data Intelligence Enrichment with Robust Backoff...")
    conn = sqlite3.connect("data/pharma_intel.db")
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Find signals with empty or missing entities
    cursor.execute("SELECT id, article_title, text_snippet, category, article_date FROM signals WHERE entities = '{}' OR entities IS NULL OR entities = ''")
    rows = cursor.fetchall()
    
    print(f"Found {len(rows)} signals needing enrichment.")
    
    success_count = 0
    for row in rows:
        signal_id = row['id']
        title = row['article_title']
        text = row['text_snippet']
        
        print(f"Enriching [{signal_id}]: {title[:50]}...")
        
        retry_count = 0
        while retry_count < 5:
            try:
                # Re-run AI classification just for entity extraction
                # We use the existing signal_classifier which now has robust parsing
                signals, entities = signal_classifier.process_article_with_ai(f"{title} {text}")
                
                if entities and len(entities) > 0:
                    # Update SQLite with enriched entities
                    with db_manager._get_connection() as conn_write:
                        cursor_write = conn_write.cursor()
                        cursor_write.execute("UPDATE signals SET entities = ? WHERE id = ?", (json.dumps(entities), signal_id))
                        conn_write.commit()
                    print(f"  SUCCESS: Extracted {entities.get('brands', [])}")
                    success_count += 1
                    break
                else:
                    print("  FAILED: Still no entities found.")
                    break
                
            except Exception as e:
                if "429" in str(e):
                    wait_time = (retry_count + 1) * 30
                    print(f"  RATE LIMIT: Waiting {wait_time}s...")
                    time.sleep(wait_time)
                    retry_count += 1
                    continue
                else:
                    print(f"  ERROR: {e}")
                    break
        
        # Throttling to respect API limits (conservative 10s between articles)
        time.sleep(10) 
            
    print(f"\nEnrichment Complete. {success_count} signals updated.")

if __name__ == "__main__":
    enrich()
