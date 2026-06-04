# phases/p12_analytics/analytics_collector.py

import json, sqlite3
from datetime import datetime, timedelta
from pathlib import Path

class AnalyticsCollector:
    def __init__(self, youtube_service):
        self.youtube = youtube_service
        self.db_path = Path("data/analytics/performance.db")
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS video_performance (
                video_id TEXT PRIMARY KEY,
                title TEXT,
                topic TEXT,
                views INTEGER,
                likes INTEGER,
                comments INTEGER,
                watch_time_minutes REAL,
                avg_view_duration REAL,
                click_through_rate REAL,
                subscriber_gain INTEGER,
                fetched_at TEXT
            )
        """)
        conn.commit()
        conn.close()

    def fetch_metrics(self, video_id):
        response = self.youtube.videos().list(
            part="statistics,contentDetails",
            id=video_id
        ).execute()

        stats = response["items"][0]["statistics"]
        return {
            "video_id": video_id,
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comments": int(stats.get("commentCount", 0)),
            "fetched_at": datetime.now().isoformat()
        }

    def compute_feedback_scores(self):
        """Analyze what's working to improve topic scoring."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.execute("""
            SELECT topic, AVG(views), AVG(likes), AVG(click_through_rate)
            FROM video_performance
            WHERE fetched_at > datetime('now', '-30 days')
            GROUP BY topic
            ORDER BY AVG(views) DESC
        """)
        insights = [{
            "topic_cluster": row[0],
            "avg_views": row[1],
            "avg_likes": row[2],
            "avg_ctr": row[3]
        } for row in cursor.fetchall()]
        conn.close()
        return insights