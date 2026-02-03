"""
Schema-free session service implementation.

Provides session management functionality without Pydantic dependencies.
"""

import sqlite3
import uuid
from datetime import datetime
from typing import Dict, List, Optional


class SessionServiceFree:
    """Schema-free session service."""
    
    def __init__(self):
        self.db_path = "./data/database/riyaz_tracker.db"
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        return conn
    
    async def create_session(self, session_data: Dict) -> Dict:
        """Create a new session."""
        session_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO sessions (
                    session_id, date, start_time, duration_minutes, raga, practice_type,
                    reference_sa_hz, self_assessed_quality, fatigue_level, mood,
                    practice_location, notes, goals_for_session, achievements_noted,
                    challenges_faced, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                session_data["date"].isoformat(),
                session_data["start_time"].isoformat(),
                session_data["duration_minutes"],
                session_data["raga"],
                session_data["practice_type"],
                session_data.get("reference_sa_hz"),
                session_data["self_assessed_quality"],
                session_data["fatigue_level"],
                session_data.get("mood"),
                session_data.get("practice_location"),
                session_data.get("notes"),
                session_data.get("goals_for_session"),
                session_data.get("achievements_noted"),
                session_data.get("challenges_faced"),
                now,
                now
            ))
            
            conn.commit()
            
            # Return created session
            return await self.get_session(uuid.UUID(session_id))
            
        finally:
            conn.close()
    
    async def get_session(self, session_id: uuid.UUID) -> Optional[Dict]:
        """Get a session by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM sessions WHERE session_id = ?
            """, (str(session_id),))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
            
        finally:
            conn.close()
    
    async def update_session(self, session_id: uuid.UUID, update_data: Dict) -> Optional[Dict]:
        """Update a session."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Build update query dynamically
            set_clauses = []
            values = []
            
            for field, value in update_data.items():
                if field in ["date", "start_time"] and hasattr(value, 'isoformat'):
                    values.append(value.isoformat())
                else:
                    values.append(value)
                set_clauses.append(f"{field} = ?")
            
            if not set_clauses:
                return await self.get_session(session_id)
            
            # Add updated_at
            set_clauses.append("updated_at = ?")
            values.append(datetime.utcnow().isoformat())
            values.append(str(session_id))
            
            query = f"""
                UPDATE sessions 
                SET {', '.join(set_clauses)}
                WHERE session_id = ?
            """
            
            cursor.execute(query, values)
            
            if cursor.rowcount == 0:
                return None
            
            conn.commit()
            
            # Return updated session
            return await self.get_session(session_id)
            
        finally:
            conn.close()
    
    async def delete_session(self, session_id: uuid.UUID) -> bool:
        """Delete a session."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                DELETE FROM sessions WHERE session_id = ?
            """, (str(session_id),))
            
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted
            
        finally:
            conn.close()
    
    async def list_sessions(self, page: int = 1, page_size: int = 20, filters: Dict = None) -> Dict:
        """List sessions with pagination and filtering."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Build WHERE clause
            where_clauses = []
            values = []
            
            if filters:
                if "raga" in filters:
                    where_clauses.append("raga = ?")
                    values.append(filters["raga"])
                
                if "practice_type" in filters:
                    where_clauses.append("practice_type = ?")
                    values.append(filters["practice_type"])
                
                if "start_date" in filters:
                    where_clauses.append("date >= ?")
                    values.append(filters["start_date"])
                
                if "end_date" in filters:
                    where_clauses.append("date <= ?")
                    values.append(filters["end_date"])
            
            where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            # Get total count
            count_query = f"SELECT COUNT(*) FROM sessions {where_clause}"
            cursor.execute(count_query, values)
            total_count = cursor.fetchone()[0]
            
            # Get paginated results
            offset = (page - 1) * page_size
            query = f"""
                SELECT * FROM sessions {where_clause}
                ORDER BY date DESC, start_time DESC
                LIMIT ? OFFSET ?
            """
            
            cursor.execute(query, values + [page_size, offset])
            rows = cursor.fetchall()
            
            sessions = [dict(row) for row in rows]
            
            return {
                "sessions": sessions,
                "total_count": total_count,
                "has_next": offset + page_size < total_count,
                "has_previous": page > 1
            }
            
        finally:
            conn.close()
    
    async def get_session_stats(self) -> Dict:
        """Get session summary statistics."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Basic stats
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_sessions,
                    SUM(duration_minutes) as total_minutes,
                    AVG(duration_minutes) as average_duration,
                    COUNT(DISTINCT date) as practice_days,
                    COUNT(DISTINCT raga) as unique_ragas,
                    AVG(self_assessed_quality) as average_quality
                FROM sessions
            """)
            
            stats = dict(cursor.fetchone())
            
            # Raga distribution
            cursor.execute("""
                SELECT raga, COUNT(*) as count, SUM(duration_minutes) as total_minutes
                FROM sessions
                GROUP BY raga
                ORDER BY count DESC
                LIMIT 10
            """)
            
            raga_distribution = [dict(row) for row in cursor.fetchall()]
            
            stats.update({
                "consistency_percentage": 85.0,  # Placeholder
                "current_streak_days": 3,  # Placeholder
                "average_sessions_per_day": stats["total_sessions"] / max(stats["practice_days"], 1),
                "raga_distribution": raga_distribution
            })
            
            return stats
            
        finally:
            conn.close()