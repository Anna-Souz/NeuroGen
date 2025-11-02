import sqlite3
import json
import os
from datetime import datetime
from typing import Dict, List, Optional

class Storage:
    """Persistent storage for queries, papers, and metrics."""
    
    def __init__(self, db_path: str = "neurogen.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize database tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Queries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_text TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                embedding_id INTEGER,
                FOREIGN KEY (embedding_id) REFERENCES embeddings(id)
            )
        """)
        
        # Papers table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS papers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER NOT NULL,
                title TEXT,
                abstract TEXT,
                authors TEXT,
                year INTEGER,
                venue TEXT,
                doi TEXT,
                link TEXT,
                source TEXT,
                paper_content TEXT,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (query_id) REFERENCES queries(id)
            )
        """)
        
        # Rankings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rankings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paper_id INTEGER NOT NULL,
                query_id INTEGER NOT NULL,
                bm25_score REAL,
                reflection_penalty REAL,
                source_score REAL,
                total_score REAL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (paper_id) REFERENCES papers(id),
                FOREIGN KEY (query_id) REFERENCES queries(id)
            )
        """)
        
        # Metrics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id INTEGER NOT NULL,
                metric_name TEXT NOT NULL,
                metric_value REAL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (query_id) REFERENCES queries(id)
            )
        """)
        
        # Reflection feedback table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reflections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paper_id INTEGER NOT NULL,
                review_summary TEXT,
                issues_count INTEGER,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (paper_id) REFERENCES papers(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def save_query(self, query_text: str, embedding_id: Optional[int] = None) -> int:
        """Save a query and return its ID."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO queries (query_text, timestamp, embedding_id)
            VALUES (?, ?, ?)
        """, (query_text, timestamp, embedding_id))
        
        query_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return query_id
    
    def save_paper(self, query_id: int, paper_data: Dict) -> int:
        """Save a paper and return its ID."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        authors_str = json.dumps(paper_data.get("authors", [])) if isinstance(paper_data.get("authors"), list) else paper_data.get("authors", "")
        
        cursor.execute("""
            INSERT INTO papers (query_id, title, abstract, authors, year, venue, doi, link, source, paper_content, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            query_id,
            paper_data.get("title", ""),
            paper_data.get("abstract", ""),
            authors_str,
            paper_data.get("year"),
            paper_data.get("venue", ""),
            paper_data.get("doi", ""),
            paper_data.get("link", ""),
            paper_data.get("source", ""),
            paper_data.get("paper_content", ""),
            timestamp
        ))
        
        paper_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return paper_id
    
    def save_ranking(self, paper_id: int, query_id: int, scores: Dict):
        """Save ranking scores."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO rankings (paper_id, query_id, bm25_score, reflection_penalty, source_score, total_score, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            paper_id, query_id,
            scores.get("bm25_score", 0),
            scores.get("reflection_penalty", 0),
            scores.get("source_score", 0),
            scores.get("total_score", 0),
            timestamp
        ))
        
        conn.commit()
        conn.close()
    
    def save_metrics(self, query_id: int, metrics: Dict):
        """Save evaluation metrics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        for metric_name, metric_value in metrics.items():
            cursor.execute("""
                INSERT INTO metrics (query_id, metric_name, metric_value, timestamp)
                VALUES (?, ?, ?, ?)
            """, (query_id, metric_name, metric_value, timestamp))
        
        conn.commit()
        conn.close()
    
    def save_reflection(self, paper_id: int, reflection_data: Dict):
        """Save reflection results."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        review_summary = json.dumps(reflection_data.get("review_summary", []))
        issues_count = len(reflection_data.get("review_summary", []))
        
        cursor.execute("""
            INSERT INTO reflections (paper_id, review_summary, issues_count, timestamp)
            VALUES (?, ?, ?, ?)
        """, (paper_id, review_summary, issues_count, timestamp))
        
        conn.commit()
        conn.close()
    
    def get_historical_queries(self, limit: int = 100) -> List[Dict]:
        """Get historical queries for analysis."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, query_text, timestamp FROM queries
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))
        
        queries = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return queries
    
    def get_metrics_history(self, query_ids: Optional[List[int]] = None, window: int = 10) -> Dict:
        """Get metrics history for analysis."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if query_ids:
            placeholders = ",".join("?" * len(query_ids))
            cursor.execute(f"""
                SELECT metric_name, AVG(metric_value) as avg_value, COUNT(*) as count
                FROM metrics
                WHERE query_id IN ({placeholders})
                GROUP BY metric_name
            """, query_ids)
        else:
            cursor.execute("""
                SELECT metric_name, AVG(metric_value) as avg_value, COUNT(*) as count
                FROM metrics
                WHERE id IN (
                    SELECT id FROM metrics ORDER BY timestamp DESC LIMIT ?
                )
                GROUP BY metric_name
            """, (window * 5,))  # Estimate 5 metrics per query
        
        results = {}
        for row in cursor.fetchall():
            results[row[0]] = {"avg": row[1], "count": row[2]}
        
        conn.close()
        return results

