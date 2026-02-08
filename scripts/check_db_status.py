import sqlite3
import json
import os

db_path = "data/pharma_intel.db"

def check_db():
    if not os.path.exists(db_path):
        print(f"DB not found at {db_path}")
        return

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    print("--- Database Summary ---")
    
    # Check signals
    cursor.execute("SELECT count(*) FROM signals")
    signals_count = cursor.fetchone()[0]
    print(f"Total Signals: {signals_count}")

    # Check alerts
    cursor.execute("SELECT count(*) FROM alerts")
    alerts_count = cursor.fetchone()[0]
    print(f"Total Alerts: {alerts_count}")

    # Check categories
    cursor.execute("SELECT category, count(*) FROM signals GROUP BY category")
    print("Signals by Category:")
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]}")

    # Check recent signals
    print("\nRecent 5 Signals:")
    cursor.execute("SELECT article_title, article_date, category FROM signals ORDER BY timestamp DESC LIMIT 5")
    for row in cursor.fetchall():
        print(f"  [{row['article_date']}] {row['category']}: {row['article_title'][:50]}...")

    # Check alert details
    print("\nRecent 5 Alerts:")
    cursor.execute("SELECT title, severity, timestamp FROM alerts ORDER BY timestamp DESC LIMIT 5")
    for row in cursor.fetchall():
        print(f"  [{row['timestamp']}] {row['severity']}: {row['title'][:50]}...")

    conn.close()

if __name__ == "__main__":
    check_db()
