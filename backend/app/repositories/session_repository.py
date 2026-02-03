"""
Session repository for data access operations.
"""

from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import and_, desc, func
from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.models import RiyazSession
from .base_repository import BaseRepository

logger = get_logger("repositories.session")


class SessionRepository(BaseRepository[RiyazSession, dict, dict]):
    """
    Repository for session data access operations.
    
    Provides specialized queries for session management while maintaining
    strict separation from business logic.
    """
    
    def __init__(self, db: Session):
        super().__init__(RiyazSession, db)
    
    def get_by_session_id(self, session_id: UUID) -> Optional[RiyazSession]:
        """
        Get session by session_id UUID.
        
        Args:
            session_id: Session UUID
            
        Returns:
            Session if found, None otherwise
        """
        try:
            return self.db.query(RiyazSession).filter(
                RiyazSession.session_id == session_id
            ).first()
        except Exception as e:
            logger.error(f"Failed to get session by session_id {session_id}: {e}")
            raise
    
    def get_sessions_by_date_range(
        self, 
        start_date: date, 
        end_date: date,
        skip: int = 0,
        limit: int = 100
    ) -> List[RiyazSession]:
        """
        Get sessions within date range.
        
        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of sessions in date range
        """
        try:
            return self.db.query(RiyazSession).filter(
                and_(
                    RiyazSession.date >= start_date,
                    RiyazSession.date <= end_date
                )
            ).order_by(desc(RiyazSession.date)).offset(skip).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get sessions by date range {start_date}-{end_date}: {e}")
            raise
    
    def get_sessions_by_raga(
        self, 
        raga: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[RiyazSession]:
        """
        Get sessions by raga.
        
        Args:
            raga: Raga name
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of sessions for the raga
        """
        try:
            return self.db.query(RiyazSession).filter(
                RiyazSession.raga == raga
            ).order_by(desc(RiyazSession.date)).offset(skip).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get sessions by raga {raga}: {e}")
            raise
    
    def get_recent_sessions(self, days: int = 30, limit: int = 100) -> List[RiyazSession]:
        """
        Get recent sessions within specified days.
        
        Args:
            days: Number of days to look back
            limit: Maximum number of sessions to return
            
        Returns:
            List of recent sessions
        """
        try:
            cutoff_date = date.today() - timedelta(days=days)
            return self.db.query(RiyazSession).filter(
                RiyazSession.date >= cutoff_date
            ).order_by(desc(RiyazSession.date)).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get recent sessions (days={days}): {e}")
            raise
    
    def get_session_dates_for_streak(self, days: int = 365) -> List[date]:
        """
        Get unique session dates for streak calculation.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of unique session dates, ordered by date descending
        """
        try:
            cutoff_date = date.today() - timedelta(days=days)
            result = self.db.query(RiyazSession.date).filter(
                RiyazSession.date >= cutoff_date
            ).distinct().order_by(desc(RiyazSession.date)).all()
            
            return [row[0] for row in result]
        except Exception as e:
            logger.error(f"Failed to get session dates for streak calculation: {e}")
            raise
    
    def get_practice_statistics(self, days: int = 30) -> Dict[str, any]:
        """
        Get practice statistics for the specified period.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with practice statistics
        """
        try:
            cutoff_date = date.today() - timedelta(days=days)
            
            # Get basic counts and aggregations
            stats_query = self.db.query(
                func.count(RiyazSession.session_id).label('total_sessions'),
                func.sum(RiyazSession.duration_minutes).label('total_minutes'),
                func.avg(RiyazSession.duration_minutes).label('avg_duration'),
                func.count(func.distinct(RiyazSession.date)).label('practice_days'),
                func.count(func.distinct(RiyazSession.raga)).label('unique_ragas')
            ).filter(RiyazSession.date >= cutoff_date).first()
            
            # Get raga distribution
            raga_stats = self.db.query(
                RiyazSession.raga,
                func.count(RiyazSession.session_id).label('session_count'),
                func.sum(RiyazSession.duration_minutes).label('total_minutes')
            ).filter(
                RiyazSession.date >= cutoff_date
            ).group_by(RiyazSession.raga).all()
            
            return {
                'total_sessions': stats_query.total_sessions or 0,
                'total_minutes': int(stats_query.total_minutes or 0),
                'average_duration': round(float(stats_query.avg_duration or 0), 1),
                'practice_days': stats_query.practice_days or 0,
                'unique_ragas': stats_query.unique_ragas or 0,
                'raga_distribution': [
                    {
                        'raga': raga,
                        'sessions': session_count,
                        'minutes': int(total_minutes or 0)
                    }
                    for raga, session_count, total_minutes in raga_stats
                ]
            }
        except Exception as e:
            logger.error(f"Failed to get practice statistics: {e}")
            raise