import sqlite3
import json
import os
from datetime import datetime
from threading import Lock
from backend.config import config

class DatabaseManager:
    _instance = None
    _lock = Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DatabaseManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        self.db_path = os.path.join(config.DATA_DIR, "pharma_intel.db")
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()
        self._initialized = True

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Signals Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    article_title TEXT,
                    article_date TEXT,
                    category TEXT,
                    entities TEXT,
                    text_snippet TEXT,
                    raw_metadata TEXT
                )
            """)
            
            # Alerts Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    title TEXT,
                    description TEXT,
                    severity TEXT,
                    type TEXT,
                    entities TEXT,
                    is_read INTEGER DEFAULT 0
                )
            """)
            
            # Market Trends / Momentum Cache
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS market_momentum (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    brand TEXT,
                    score REAL,
                    UNIQUE(date, brand)
                )
            """)

            # Brand Memory Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS brand_memory (
                    brand TEXT PRIMARY KEY,
                    history TEXT,
                    last_active TEXT,
                    sentiment_trend TEXT
                )
            """)

            # Competitor Graph Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS competitor_graph (
                    pair_key TEXT PRIMARY KEY,
                    competing_areas TEXT,
                    intensity INTEGER
                )
            """)
            
            conn.commit()

    def insert_signal(self, title, date, category, entities, text_snippet, raw_metadata=None):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO signals (article_title, article_date, category, entities, text_snippet, raw_metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                title, 
                date, 
                category.upper(), 
                json.dumps(entities), 
                text_snippet, 
                json.dumps(raw_metadata) if raw_metadata else None
            ))
            conn.commit()

    def insert_alert(self, title, description, severity, alert_type, entities):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO alerts (title, description, severity, type, entities)
                VALUES (?, ?, ?, ?, ?)
            """, (title, description, severity, alert_type, json.dumps(entities)))
            conn.commit()

    def get_all_signals(self, category=None, limit=100):
        query = "SELECT * FROM signals"
        params = []
        if category:
            query += " WHERE category = ?"
            params.append(category.upper())
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_alerts(self, limit=50):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def search_signals_by_text(self, query_terms, limit=10):
        """
        Search for signals containing the keywords. Uses filtered AND/OR logic for better RAG relevance.
        """
        STOP_WORDS = {"tell", "me", "about", "the", "and", "is", "in", "it", "to", "for", "with", "on", "at", "by", "this", "that"}
        keywords = [t for t in query_terms if t.lower() not in STOP_WORDS and len(t) > 2]
        
        if not keywords: 
            # Fallback to original terms if all were stop words
            keywords = [t for t in query_terms if len(t) > 1]
            
        if not keywords: return []
        
        # Build query: try to match as many keywords as possible
        # We'll use a scored approach: find articles matching at least one keyword, but prioritize those with more
        conditions = " OR ".join(["article_title LIKE ? OR text_snippet LIKE ?" for _ in keywords])
        params = []
        for term in keywords:
            params.extend([f"%{term}%", f"%{term}%"])
        params.append(limit)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Order by title match first, then snippet (simple relevance proxy)
            cursor.execute(f"SELECT * FROM signals WHERE {conditions} ORDER BY timestamp DESC LIMIT ?", params)
            return [dict(row) for row in cursor.fetchall()]

    def count_brand_mentions(self, brands):
        """
        Counts mentions of specific brands in all signals.
        """
        counts = {}
        with self._get_connection() as conn:
            cursor = conn.cursor()
            for brand in brands:
                cursor.execute("SELECT COUNT(*) FROM signals WHERE article_title LIKE ? OR text_snippet LIKE ?", (f"%{brand}%", f"%{brand}%"))
                counts[brand] = cursor.fetchone()[0]
        return counts

    def get_recent_activity(self, days=7):
        """
        Retrieves all signals from the last N days.
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            # Note: We use CURRENT_TIMESTAMP and sqlite's date functions
            cursor.execute("SELECT * FROM signals WHERE timestamp >= datetime('now', ?)", (f"-{days} days",))
            return [dict(row) for row in cursor.fetchall()]

    def get_all_signals_count(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM signals")
            return cursor.fetchone()[0]

    # Brand Memory Methods
    def update_brand_memory(self, brand, history, last_active, sentiment_trend):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO brand_memory (brand, history, last_active, sentiment_trend)
                VALUES (?, ?, ?, ?)
            """, (brand, json.dumps(history), last_active, json.dumps(sentiment_trend)))
            conn.commit()

    def get_brand_memory(self, brand):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM brand_memory WHERE brand = ?", (brand,))
            row = cursor.fetchone()
            if row:
                res = dict(row)
                res["history"] = json.loads(res["history"])
                res["sentiment_trend"] = json.loads(res["sentiment_trend"])
                return res
        return None

    # Competitor Graph Methods
    def update_competitor_relationship(self, pair_key, competing_areas, intensity):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO competitor_graph (pair_key, competing_areas, intensity)
                VALUES (?, ?, ?)
            """, (pair_key, json.dumps(competing_areas), intensity))
            conn.commit()

    def get_competitors_graph(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM competitor_graph")
            rows = cursor.fetchall()
            return {row["pair_key"]: {"competing_areas": json.loads(row["competing_areas"]), "intensity": row["intensity"]} for row in rows}

db_manager = DatabaseManager()
