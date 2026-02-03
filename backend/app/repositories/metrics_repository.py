"""
Metrics repository for data access operations.
"""

from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import and_, desc, func
from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.models import SessionMetrics, RecordingMetrics, DailySummary, RollingAverages, ConsistencyIndices
from .base_repository import BaseRepository

logger = get_logger("repositories.metrics")


class SessionMetricsRepository(BaseRepository[SessionMetrics, dict, dict]):
    """
    Repository for session metrics data access operations.
    
    Provides specialized queries for session-level performance metrics.
    """
    
    def __init__(self, db: Session):
        super().__init__(SessionMetrics, db)
    
    def get_by_session_id(self, session_id: UUID) -> List[SessionMetrics]:
        """
        Get all metrics for a session.
        
        Args:
            session_id: Session UUID
            
        Returns:
            List of session metrics
        """
        try:
            return self.db.query(SessionMetrics).filter(
                SessionMetrics.session_id == session_id
            ).order_by(SessionMetrics.computed_at.desc()).all()
        except Exception as e:
            logger.error(f"Failed to get session metrics for session {session_id}: {e}")
            raise
    
    def get_latest_by_session(self, session_id: UUID, algorithm: str) -> Optional[SessionMetrics]:
        """
        Get the latest metrics for a session and algorithm.
        
        Args:
            session_id: Session UUID
            algorithm: Computation algorithm name
            
        Returns:
            Latest session metrics if found, None otherwise
        """
        try:
            return self.db.query(SessionMetrics).filter(
                SessionMetrics.session_id == session_id,
                SessionMetrics.computation_algorithm == algorithm
            ).order_by(SessionMetrics.computed_at.desc()).first()
        except Exception as e:
            logger.error(f"Failed to get latest session metrics for session {session_id}, algorithm {algorithm}: {e}")
            raise
    
    def get_score_trends(
        self, 
        days: int = 30,
        algorithm: Optional[str] = None
    ) -> List[Dict]:
        """
        Get score trends over time.
        
        Args:
            days: Number of days to look back
            algorithm: Optional algorithm filter
            
        Returns:
            List of score trend data
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            query = self.db.query(
                SessionMetrics.computed_at,
                SessionMetrics.technical_proficiency_score,
                SessionMetrics.musical_expression_score,
                SessionMetrics.overall_session_score
            ).filter(SessionMetrics.computed_at >= cutoff_date)
            
            if algorithm:
                query = query.filter(SessionMetrics.computation_algorithm == algorithm)
            
            results = query.order_by(SessionMetrics.computed_at).all()
            
            return [
                {
                    'date': result.computed_at.date(),
                    'technical_score': result.technical_proficiency_score,
                    'expression_score': result.musical_expression_score,
                    'overall_score': result.overall_session_score
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Failed to get score trends: {e}")
            raise


class RecordingMetricsRepository(BaseRepository[RecordingMetrics, dict, dict]):
    """
    Repository for recording metrics data access operations.
    
    Provides specialized queries for recording-level performance metrics.
    """
    
    def __init__(self, db: Session):
        super().__init__(RecordingMetrics, db)
    
    def get_by_recording_id(self, recording_id: UUID) -> List[RecordingMetrics]:
        """
        Get all metrics for a recording.
        
        Args:
            recording_id: Recording UUID
            
        Returns:
            List of recording metrics
        """
        try:
            return self.db.query(RecordingMetrics).filter(
                RecordingMetrics.recording_id == recording_id
            ).order_by(RecordingMetrics.computed_at.desc()).all()
        except Exception as e:
            logger.error(f"Failed to get recording metrics for recording {recording_id}: {e}")
            raise


class DailySummaryRepository(BaseRepository[DailySummary, dict, dict]):
    """
    Repository for daily summary data access operations.
    
    Provides specialized queries for daily practice summaries.
    """
    
    def __init__(self, db: Session):
        super().__init__(DailySummary, db)
    
    def get_by_date(self, target_date: date) -> Optional[DailySummary]:
        """
        Get daily summary for a specific date.
        
        Args:
            target_date: Target date
            
        Returns:
            Daily summary if found, None otherwise
        """
        try:
            return self.db.query(DailySummary).filter(
                DailySummary.date == target_date
            ).first()
        except Exception as e:
            logger.error(f"Failed to get daily summary for date {target_date}: {e}")
            raise
    
    def get_date_range(
        self, 
        start_date: date, 
        end_date: date
    ) -> List[DailySummary]:
        """
        Get daily summaries within date range.
        
        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            
        Returns:
            List of daily summaries in date range
        """
        try:
            return self.db.query(DailySummary).filter(
                and_(
                    DailySummary.date >= start_date,
                    DailySummary.date <= end_date
                )
            ).order_by(DailySummary.date).all()
        except Exception as e:
            logger.error(f"Failed to get daily summaries for date range {start_date}-{end_date}: {e}")
            raise
    
    def get_recent_summaries(self, days: int = 30) -> List[DailySummary]:
        """
        Get recent daily summaries.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of recent daily summaries
        """
        try:
            cutoff_date = date.today() - timedelta(days=days)
            return self.db.query(DailySummary).filter(
                DailySummary.date >= cutoff_date
            ).order_by(desc(DailySummary.date)).all()
        except Exception as e:
            logger.error(f"Failed to get recent daily summaries (days={days}): {e}")
            raise


class RollingAveragesRepository(BaseRepository[RollingAverages, dict, dict]):
    """
    Repository for rolling averages data access operations.
    
    Provides specialized queries for trend analysis data.
    """
    
    def __init__(self, db: Session):
        super().__init__(RollingAverages, db)
    
    def get_by_window(
        self, 
        window_days: int, 
        end_date: Optional[date] = None,
        limit: int = 100
    ) -> List[RollingAverages]:
        """
        Get rolling averages for a specific window size.
        
        Args:
            window_days: Window size in days
            end_date: Optional end date filter
            limit: Maximum number of records to return
            
        Returns:
            List of rolling averages
        """
        try:
            query = self.db.query(RollingAverages).filter(
                RollingAverages.window_days == window_days
            )
            
            if end_date:
                query = query.filter(RollingAverages.end_date <= end_date)
            
            return query.order_by(desc(RollingAverages.end_date)).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get rolling averages for window {window_days}: {e}")
            raise
    
    def get_latest_by_window(self, window_days: int) -> Optional[RollingAverages]:
        """
        Get the latest rolling average for a window size.
        
        Args:
            window_days: Window size in days
            
        Returns:
            Latest rolling average if found, None otherwise
        """
        try:
            return self.db.query(RollingAverages).filter(
                RollingAverages.window_days == window_days
            ).order_by(desc(RollingAverages.end_date)).first()
        except Exception as e:
            logger.error(f"Failed to get latest rolling average for window {window_days}: {e}")
            raise


class ConsistencyIndicesRepository(BaseRepository[ConsistencyIndices, dict, dict]):
    """
    Repository for consistency indices data access operations.
    
    Provides specialized queries for consistency measurement data.
    """
    
    def __init__(self, db: Session):
        super().__init__(ConsistencyIndices, db)
    
    def get_by_period(
        self, 
        start_date: date, 
        end_date: date
    ) -> List[ConsistencyIndices]:
        """
        Get consistency indices for a specific period.
        
        Args:
            start_date: Period start date
            end_date: Period end date
            
        Returns:
            List of consistency indices
        """
        try:
            return self.db.query(ConsistencyIndices).filter(
                and_(
                    ConsistencyIndices.start_date >= start_date,
                    ConsistencyIndices.end_date <= end_date
                )
            ).order_by(ConsistencyIndices.computed_at.desc()).all()
        except Exception as e:
            logger.error(f"Failed to get consistency indices for period {start_date}-{end_date}: {e}")
            raise
    
    def get_recent_indices(self, days: int = 90) -> List[ConsistencyIndices]:
        """
        Get recent consistency indices.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of recent consistency indices
        """
        try:
            cutoff_date = date.today() - timedelta(days=days)
            return self.db.query(ConsistencyIndices).filter(
                ConsistencyIndices.end_date >= cutoff_date
            ).order_by(desc(ConsistencyIndices.end_date)).all()
        except Exception as e:
            logger.error(f"Failed to get recent consistency indices (days={days}): {e}")
            raise