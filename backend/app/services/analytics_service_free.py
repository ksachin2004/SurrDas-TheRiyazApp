"""
Schema-free analytics service implementation.

Provides analytics functionality without Pydantic dependencies.
"""

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional


class AnalyticsServiceFree:
    """Schema-free analytics service."""
    
    def __init__(self):
        self.db_path = "./data/database/riyaz_tracker.db"
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        return conn
    
    async def get_session_summary(self, filters: Dict = None) -> Dict:
        """Get session summary analytics."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Build WHERE clause
            where_clauses = []
            values = []
            
            if filters:
                if "start_date" in filters:
                    where_clauses.append("date >= ?")
                    values.append(filters["start_date"])
                
                if "end_date" in filters:
                    where_clauses.append("date <= ?")
                    values.append(filters["end_date"])
                
                if "raga" in filters:
                    where_clauses.append("raga = ?")
                    values.append(filters["raga"])
            
            where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            # Get summary statistics
            cursor.execute(f"""
                SELECT 
                    COUNT(*) as total_sessions,
                    SUM(duration_minutes) as total_minutes,
                    AVG(duration_minutes) as average_duration,
                    COUNT(DISTINCT date) as practice_days,
                    COUNT(DISTINCT raga) as unique_ragas,
                    AVG(self_assessed_quality) as average_quality,
                    AVG(fatigue_level) as average_fatigue,
                    MIN(date) as first_session_date,
                    MAX(date) as last_session_date
                FROM sessions {where_clause}
            """, values)
            
            summary = dict(cursor.fetchone())
            
            # Calculate additional metrics
            if summary["practice_days"] and summary["practice_days"] > 0:
                summary["average_sessions_per_day"] = summary["total_sessions"] / summary["practice_days"]
            else:
                summary["average_sessions_per_day"] = 0
            
            # Get practice type distribution
            cursor.execute(f"""
                SELECT practice_type, COUNT(*) as count, SUM(duration_minutes) as total_minutes
                FROM sessions {where_clause}
                GROUP BY practice_type
                ORDER BY count DESC
            """, values)
            
            practice_types = [dict(row) for row in cursor.fetchall()]
            summary["practice_type_distribution"] = practice_types
            
            return summary
            
        finally:
            conn.close()
    
    async def get_practice_trends(self, period: str, metric: str) -> Dict:
        """Get practice trend analytics."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Determine date grouping based on period
            if period == "week":
                date_format = "%Y-W%W"
                date_label = "Week"
            elif period == "month":
                date_format = "%Y-%m"
                date_label = "Month"
            elif period == "quarter":
                date_format = "%Y-Q"
                date_label = "Quarter"
            else:  # year
                date_format = "%Y"
                date_label = "Year"
            
            # Build query based on metric
            if metric == "duration":
                value_expr = "SUM(duration_minutes)"
                value_label = "Total Minutes"
            elif metric == "quality":
                value_expr = "AVG(self_assessed_quality)"
                value_label = "Average Quality"
            elif metric == "consistency":
                value_expr = "COUNT(DISTINCT date)"
                value_label = "Practice Days"
            else:  # frequency
                value_expr = "COUNT(*)"
                value_label = "Session Count"
            
            # Get trend data (simplified for SQLite)
            cursor.execute(f"""
                SELECT 
                    strftime('{date_format}', date) as period,
                    {value_expr} as value,
                    COUNT(*) as session_count,
                    COUNT(DISTINCT date) as practice_days
                FROM sessions
                WHERE date >= date('now', '-1 year')
                GROUP BY strftime('{date_format}', date)
                ORDER BY period
            """)
            
            trends = []
            for row in cursor.fetchall():
                trends.append({
                    "period": row["period"],
                    "value": row["value"],
                    "session_count": row["session_count"],
                    "practice_days": row["practice_days"]
                })
            
            return {
                "metric": metric,
                "period": period,
                "value_label": value_label,
                "trends": trends
            }
            
        finally:
            conn.close()
    
    async def get_raga_distribution(self, filters: Dict = None) -> Dict:
        """Get raga practice distribution analytics."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Build WHERE clause
            where_clauses = []
            values = []
            
            if filters:
                if "start_date" in filters:
                    where_clauses.append("date >= ?")
                    values.append(filters["start_date"])
                
                if "end_date" in filters:
                    where_clauses.append("date <= ?")
                    values.append(filters["end_date"])
            
            where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            # Get raga distribution
            cursor.execute(f"""
                SELECT 
                    raga,
                    COUNT(*) as session_count,
                    SUM(duration_minutes) as total_minutes,
                    AVG(duration_minutes) as average_duration,
                    AVG(self_assessed_quality) as average_quality,
                    COUNT(DISTINCT date) as practice_days
                FROM sessions {where_clause}
                GROUP BY raga
                ORDER BY session_count DESC
            """, values)
            
            distribution = [dict(row) for row in cursor.fetchall()]
            
            # Calculate percentages
            total_sessions = sum(item["session_count"] for item in distribution)
            total_minutes = sum(item["total_minutes"] for item in distribution)
            
            for item in distribution:
                item["session_percentage"] = (item["session_count"] / total_sessions * 100) if total_sessions > 0 else 0
                item["time_percentage"] = (item["total_minutes"] / total_minutes * 100) if total_minutes > 0 else 0
            
            return {
                "total_sessions": total_sessions,
                "total_minutes": total_minutes,
                "unique_ragas": len(distribution),
                "distribution": distribution
            }
            
        finally:
            conn.close()
    
    async def get_quality_analysis(self, filters: Dict = None) -> Dict:
        """Get quality analysis over time."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            period = filters.get("period", "month") if filters else "month"
            raga_filter = filters.get("raga") if filters else None
            
            # Build WHERE clause
            where_clauses = []
            values = []
            
            if raga_filter:
                where_clauses.append("raga = ?")
                values.append(raga_filter)
            
            where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            # Get quality trends
            if period == "week":
                date_format = "%Y-W%W"
            elif period == "month":
                date_format = "%Y-%m"
            else:  # quarter
                date_format = "%Y-Q"
            
            cursor.execute(f"""
                SELECT 
                    strftime('{date_format}', date) as period,
                    AVG(self_assessed_quality) as average_quality,
                    MIN(self_assessed_quality) as min_quality,
                    MAX(self_assessed_quality) as max_quality,
                    COUNT(*) as session_count
                FROM sessions {where_clause}
                WHERE date >= date('now', '-1 year')
                GROUP BY strftime('{date_format}', date)
                ORDER BY period
            """, values)
            
            quality_trends = [dict(row) for row in cursor.fetchall()]
            
            # Get quality distribution
            cursor.execute(f"""
                SELECT 
                    self_assessed_quality as quality_rating,
                    COUNT(*) as count,
                    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM sessions {where_clause}) as percentage
                FROM sessions {where_clause}
                GROUP BY self_assessed_quality
                ORDER BY self_assessed_quality
            """, values)
            
            quality_distribution = [dict(row) for row in cursor.fetchall()]
            
            return {
                "period": period,
                "raga": raga_filter,
                "quality_trends": quality_trends,
                "quality_distribution": quality_distribution
            }
            
        finally:
            conn.close()
    
    async def get_consistency_metrics(self, filters: Dict = None) -> Dict:
        """Get practice consistency metrics."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Build WHERE clause
            where_clauses = []
            values = []
            
            if filters:
                if "start_date" in filters:
                    where_clauses.append("date >= ?")
                    values.append(filters["start_date"])
                
                if "end_date" in filters:
                    where_clauses.append("date <= ?")
                    values.append(filters["end_date"])
            
            where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            # Get basic consistency metrics
            cursor.execute(f"""
                SELECT 
                    COUNT(DISTINCT date) as practice_days,
                    COUNT(*) as total_sessions,
                    MIN(date) as first_date,
                    MAX(date) as last_date
                FROM sessions {where_clause}
            """, values)
            
            basic_stats = dict(cursor.fetchone())
            
            # Calculate consistency percentage (simplified)
            if basic_stats["first_date"] and basic_stats["last_date"]:
                from datetime import datetime
                first_date = datetime.fromisoformat(basic_stats["first_date"])
                last_date = datetime.fromisoformat(basic_stats["last_date"])
                total_days = (last_date - first_date).days + 1
                consistency_percentage = (basic_stats["practice_days"] / total_days * 100) if total_days > 0 else 0
            else:
                consistency_percentage = 0
            
            # Get weekly consistency
            cursor.execute(f"""
                SELECT 
                    strftime('%Y-W%W', date) as week,
                    COUNT(DISTINCT date) as practice_days,
                    COUNT(*) as sessions
                FROM sessions {where_clause}
                WHERE date >= date('now', '-12 weeks')
                GROUP BY strftime('%Y-W%W', date)
                ORDER BY week
            """, values)
            
            weekly_consistency = [dict(row) for row in cursor.fetchall()]
            
            return {
                "practice_days": basic_stats["practice_days"],
                "total_sessions": basic_stats["total_sessions"],
                "consistency_percentage": consistency_percentage,
                "average_sessions_per_day": basic_stats["total_sessions"] / max(basic_stats["practice_days"], 1),
                "weekly_consistency": weekly_consistency
            }
            
        finally:
            conn.close()
    
    async def get_session_detailed_analytics(self, session_id: str) -> Optional[Dict]:
        """Get detailed analytics for a specific session."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Get session details
            cursor.execute("""
                SELECT * FROM sessions WHERE session_id = ?
            """, (session_id,))
            
            session = cursor.fetchone()
            if not session:
                return None
            
            session_dict = dict(session)
            
            # Get comparative metrics for the same raga
            cursor.execute("""
                SELECT 
                    AVG(self_assessed_quality) as raga_avg_quality,
                    AVG(duration_minutes) as raga_avg_duration,
                    COUNT(*) as raga_session_count
                FROM sessions 
                WHERE raga = ? AND session_id != ?
            """, (session_dict["raga"], session_id))
            
            raga_stats = dict(cursor.fetchone())
            
            # Get recent sessions for comparison
            cursor.execute("""
                SELECT 
                    date,
                    self_assessed_quality,
                    duration_minutes,
                    fatigue_level
                FROM sessions 
                WHERE date <= ? 
                ORDER BY date DESC 
                LIMIT 5
            """, (session_dict["date"],))
            
            recent_sessions = [dict(row) for row in cursor.fetchall()]
            
            return {
                "session": session_dict,
                "raga_comparison": raga_stats,
                "recent_sessions": recent_sessions,
                "analysis": {
                    "quality_vs_raga_average": session_dict["self_assessed_quality"] - (raga_stats["raga_avg_quality"] or 0),
                    "duration_vs_raga_average": session_dict["duration_minutes"] - (raga_stats["raga_avg_duration"] or 0),
                }
            }
            
        finally:
            conn.close()