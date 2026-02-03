"""
Analytics service for comprehensive data analysis and metrics computation.

Provides business logic for computing session metrics, daily summaries,
rolling averages, and consistency indices from raw session and audio data.
"""

import json
import numpy as np
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.models import (
    RiyazSession, AudioRecording, SessionMetrics, DailySummary, 
    RollingAverages, ConsistencyIndices, SubjectiveAssessment
)
from ..repositories import (
    SessionRepository, SessionMetricsRepository, DailySummaryRepository,
    RollingAveragesRepository, ConsistencyIndicesRepository, SubjectiveAssessmentRepository
)

logger = get_logger("services.analytics")


class AnalyticsService:
    """
    Service for analytics computation and data aggregation.
    
    Handles the computation of derived metrics and cached analytics
    while maintaining separation from data access concerns.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.session_repo = SessionRepository(db)
        self.metrics_repo = SessionMetricsRepository(db)
        self.summary_repo = DailySummaryRepository(db)
        self.rolling_repo = RollingAveragesRepository(db)
        self.consistency_repo = ConsistencyIndicesRepository(db)
        self.assessment_repo = SubjectiveAssessmentRepository(db)
    
    def compute_session_metrics(
        self, 
        session_id: UUID, 
        algorithm: str = "basic_v1",
        force_recompute: bool = False
    ) -> Optional[SessionMetrics]:
        """
        Compute comprehensive metrics for a session.
        
        Args:
            session_id: Session UUID
            algorithm: Computation algorithm identifier
            force_recompute: Whether to recompute existing metrics
            
        Returns:
            Computed session metrics
        """
        try:
            # Check if metrics already exist
            if not force_recompute:
                existing = self.metrics_repo.get_latest_by_session(session_id, algorithm)
                if existing:
                    logger.info(f"Using existing session metrics for {session_id}")
                    return existing
            
            # Get session data
            session = self.session_repo.get_by_session_id(session_id)
            if not session:
                logger.error(f"Session {session_id} not found")
                return None
            
            # Get subjective assessment for correlation
            assessment = self.assessment_repo.get_by_session_id(session_id)
            
            # Compute basic metrics (placeholder implementation)
            metrics_data = self._compute_basic_session_metrics(session, assessment)
            
            # Create metrics record
            metrics = SessionMetrics(
                session_id=str(session_id),
                computation_algorithm=algorithm,
                algorithm_version="1.0",
                **metrics_data
            )
            
            self.db.add(metrics)
            self.db.commit()
            self.db.refresh(metrics)
            
            logger.info(f"Computed session metrics for {session_id}")
            return metrics
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to compute session metrics for {session_id}: {e}")
            raise
    
    def compute_daily_summary(
        self, 
        target_date: date,
        force_recompute: bool = False
    ) -> Optional[DailySummary]:
        """
        Compute daily practice summary.
        
        Args:
            target_date: Date to compute summary for
            force_recompute: Whether to recompute existing summary
            
        Returns:
            Computed daily summary
        """
        try:
            # Check if summary already exists
            if not force_recompute:
                existing = self.summary_repo.get_by_date(target_date)
                if existing:
                    logger.info(f"Using existing daily summary for {target_date}")
                    return existing
            
            # Get sessions for the date
            sessions = self.session_repo.get_sessions_by_date_range(target_date, target_date)
            
            if not sessions:
                logger.info(f"No sessions found for {target_date}")
                return None
            
            # Compute summary data
            summary_data = self._compute_daily_summary_data(sessions, target_date)
            
            # Create or update summary record
            existing = self.summary_repo.get_by_date(target_date)
            if existing:
                for key, value in summary_data.items():
                    setattr(existing, key, value)
                existing.computed_at = datetime.now()
                existing.source_data_version = "1.0"
                self.db.commit()
                self.db.refresh(existing)
                summary = existing
            else:
                summary = DailySummary(
                    date=target_date,
                    computed_at=datetime.now(),
                    source_data_version="1.0",
                    **summary_data
                )
                self.db.add(summary)
                self.db.commit()
                self.db.refresh(summary)
            
            logger.info(f"Computed daily summary for {target_date}")
            return summary
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to compute daily summary for {target_date}: {e}")
            raise
    
    def compute_rolling_averages(
        self, 
        end_date: date,
        window_days: int = 30,
        force_recompute: bool = False
    ) -> Optional[RollingAverages]:
        """
        Compute rolling averages for trend analysis.
        
        Args:
            end_date: End date of the window
            window_days: Size of the rolling window
            force_recompute: Whether to recompute existing averages
            
        Returns:
            Computed rolling averages
        """
        try:
            # Check if averages already exist
            if not force_recompute:
                existing = self.rolling_repo.get_latest_by_window(window_days)
                if existing and existing.end_date == end_date:
                    logger.info(f"Using existing rolling averages for {end_date}, window {window_days}")
                    return existing
            
            # Get date range
            start_date = end_date - timedelta(days=window_days - 1)
            
            # Get daily summaries for the period
            summaries = self.summary_repo.get_date_range(start_date, end_date)
            
            if not summaries:
                logger.info(f"No summaries found for rolling average period {start_date} to {end_date}")
                return None
            
            # Compute rolling averages
            averages_data = self._compute_rolling_averages_data(summaries, window_days)
            
            # Create averages record
            averages = RollingAverages(
                end_date=end_date,
                window_days=window_days,
                computed_at=datetime.now(),
                **averages_data
            )
            
            self.db.add(averages)
            self.db.commit()
            self.db.refresh(averages)
            
            logger.info(f"Computed rolling averages for {end_date}, window {window_days}")
            return averages
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to compute rolling averages for {end_date}: {e}")
            raise
    
    def compute_consistency_indices(
        self, 
        start_date: date,
        end_date: date,
        force_recompute: bool = False
    ) -> Optional[ConsistencyIndices]:
        """
        Compute consistency indices for a period.
        
        Args:
            start_date: Start date of the period
            end_date: End date of the period
            force_recompute: Whether to recompute existing indices
            
        Returns:
            Computed consistency indices
        """
        try:
            # Get sessions for the period
            sessions = self.session_repo.get_sessions_by_date_range(start_date, end_date)
            
            if not sessions:
                logger.info(f"No sessions found for consistency period {start_date} to {end_date}")
                return None
            
            # Compute consistency indices
            indices_data = self._compute_consistency_indices_data(sessions)
            
            # Create indices record
            indices = ConsistencyIndices(
                start_date=start_date,
                end_date=end_date,
                computed_at=datetime.now(),
                **indices_data
            )
            
            self.db.add(indices)
            self.db.commit()
            self.db.refresh(indices)
            
            logger.info(f"Computed consistency indices for {start_date} to {end_date}")
            return indices
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to compute consistency indices for {start_date} to {end_date}: {e}")
            raise
    
    def get_practice_insights(self, days: int = 30) -> Dict:
        """
        Get comprehensive practice insights for a period.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with practice insights
        """
        try:
            end_date = date.today()
            start_date = end_date - timedelta(days=days - 1)
            
            # Get basic statistics
            stats = self.session_repo.get_practice_statistics(days)
            
            # Get recent summaries
            summaries = self.summary_repo.get_recent_summaries(days)
            
            # Get satisfaction trends
            satisfaction_trends = self.assessment_repo.get_satisfaction_trends(days)
            
            # Get score trends
            score_trends = self.metrics_repo.get_score_trends(days)
            
            # Get rolling averages
            rolling_30d = self.rolling_repo.get_latest_by_window(30)
            rolling_7d = self.rolling_repo.get_latest_by_window(7)
            
            # Get consistency indices
            consistency = self.consistency_repo.get_recent_indices(days)
            
            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': days
                },
                'basic_stats': stats,
                'daily_summaries': [
                    {
                        'date': s.date.isoformat(),
                        'sessions': s.session_count,
                        'minutes': s.total_practice_minutes,
                        'avg_technical_score': s.avg_technical_score,
                        'avg_satisfaction': s.avg_satisfaction
                    }
                    for s in summaries
                ],
                'satisfaction_trends': satisfaction_trends,
                'score_trends': score_trends,
                'rolling_averages': {
                    '7_day': {
                        'technical_trend': rolling_7d.technical_trend if rolling_7d else None,
                        'consistency_trend': rolling_7d.consistency_trend if rolling_7d else None
                    } if rolling_7d else None,
                    '30_day': {
                        'technical_trend': rolling_30d.technical_trend if rolling_30d else None,
                        'consistency_trend': rolling_30d.consistency_trend if rolling_30d else None
                    } if rolling_30d else None
                },
                'consistency': [
                    {
                        'period': f"{c.start_date} to {c.end_date}",
                        'practice_frequency': c.practice_frequency_score,
                        'technical_consistency': c.technical_consistency
                    }
                    for c in consistency
                ]
            }
            
        except Exception as e:
            logger.error(f"Failed to get practice insights: {e}")
            raise
    
    def _compute_basic_session_metrics(
        self, 
        session: RiyazSession, 
        assessment: Optional[SubjectiveAssessment]
    ) -> Dict:
        """
        Compute basic session metrics (placeholder implementation).
        
        Args:
            session: Session data
            assessment: Optional subjective assessment
            
        Returns:
            Dictionary with computed metrics
        """
        # This is a placeholder implementation
        # In a real system, this would analyze audio data and compute actual metrics
        
        base_score = 70.0
        
        # Adjust based on session duration (longer sessions might show fatigue)
        duration_factor = max(0.8, 1.0 - (session.total_duration_minutes - 30) * 0.01)
        
        # Adjust based on self-assessment
        quality_factor = session.self_assessed_quality / 5.0
        fatigue_factor = (6 - session.fatigue_level) / 5.0
        
        # Adjust based on subjective assessment if available
        satisfaction_factor = 1.0
        if assessment and assessment.musical_satisfaction:
            satisfaction_factor = assessment.musical_satisfaction / 10.0
        
        technical_score = base_score * duration_factor * quality_factor * 0.9
        expression_score = base_score * satisfaction_factor * quality_factor * 1.1
        overall_score = (technical_score + expression_score) / 2
        
        return {
            'technical_proficiency_score': round(technical_score, 1),
            'musical_expression_score': round(expression_score, 1),
            'overall_session_score': round(overall_score, 1),
            'sustained_note_stability': 0.8,
            'transition_smoothness': 0.7,
            'rhythm_consistency': 0.75
        }
    
    def _compute_daily_summary_data(self, sessions: List[RiyazSession], target_date: date) -> Dict:
        """
        Compute daily summary data from sessions.
        
        Args:
            sessions: List of sessions for the day
            target_date: Target date
            
        Returns:
            Dictionary with summary data
        """
        total_minutes = sum(s.total_duration_minutes for s in sessions)
        session_count = len(sessions)
        
        # Get unique ragas
        ragas = list(set(s.primary_raga for s in sessions))
        
        # Compute averages
        avg_quality = sum(s.self_assessed_quality for s in sessions) / session_count
        avg_fatigue = sum(s.fatigue_level for s in sessions) / session_count
        
        # Get session metrics if available
        technical_scores = []
        expression_scores = []
        
        for session in sessions:
            metrics = self.metrics_repo.get_latest_by_session(UUID(session.session_id), "basic_v1")
            if metrics:
                if metrics.technical_proficiency_score:
                    technical_scores.append(metrics.technical_proficiency_score)
                if metrics.musical_expression_score:
                    expression_scores.append(metrics.musical_expression_score)
        
        avg_technical = sum(technical_scores) / len(technical_scores) if technical_scores else None
        avg_expression = sum(expression_scores) / len(expression_scores) if expression_scores else None
        
        return {
            'total_practice_minutes': total_minutes,
            'session_count': session_count,
            'primary_ragas_practiced': json.dumps(ragas),
            'avg_technical_score': avg_technical,
            'avg_musical_expression': avg_expression,
            'avg_satisfaction': avg_quality * 2,  # Convert 1-5 to 1-10 scale
            'avg_vocal_condition': (6 - avg_fatigue) * 2  # Convert fatigue to condition
        }
    
    def _compute_rolling_averages_data(self, summaries: List[DailySummary], window_days: int) -> Dict:
        """
        Compute rolling averages from daily summaries.
        
        Args:
            summaries: List of daily summaries
            window_days: Window size
            
        Returns:
            Dictionary with rolling averages
        """
        if not summaries:
            return {}
        
        # Extract technical scores
        technical_scores = [s.avg_technical_score for s in summaries if s.avg_technical_score is not None]
        practice_minutes = [s.total_practice_minutes for s in summaries]
        
        # Compute trends (simple linear regression slope)
        technical_trend = self._compute_trend(technical_scores) if len(technical_scores) > 1 else 0.0
        practice_trend = self._compute_trend(practice_minutes) if len(practice_minutes) > 1 else 0.0
        
        # Compute consistency (inverse of coefficient of variation)
        consistency_trend = 1.0 / (np.std(practice_minutes) / np.mean(practice_minutes) + 0.1) if practice_minutes else 0.0
        
        return {
            'technical_trend': technical_trend,
            'practice_frequency_trend': practice_trend,
            'consistency_trend': min(consistency_trend, 1.0)
        }
    
    def _compute_consistency_indices_data(self, sessions: List[RiyazSession]) -> Dict:
        """
        Compute consistency indices from sessions.
        
        Args:
            sessions: List of sessions
            
        Returns:
            Dictionary with consistency indices
        """
        if not sessions:
            return {}
        
        # Practice frequency consistency (regularity of sessions)
        dates = [s.date for s in sessions]
        unique_dates = list(set(dates))
        date_range = (max(dates) - min(dates)).days + 1
        frequency_score = len(unique_dates) / date_range if date_range > 0 else 1.0
        
        # Session length consistency
        durations = [s.total_duration_minutes for s in sessions]
        duration_cv = np.std(durations) / np.mean(durations) if durations else 0
        length_consistency = max(0, 1.0 - duration_cv)
        
        # Raga focus consistency
        ragas = [s.primary_raga for s in sessions]
        unique_ragas = len(set(ragas))
        raga_consistency = 1.0 / (unique_ragas + 1)  # Higher consistency for fewer ragas
        
        return {
            'practice_frequency_score': min(frequency_score, 1.0),
            'session_length_consistency': min(length_consistency, 1.0),
            'raga_focus_consistency': min(raga_consistency, 1.0)
        }
    
    def _compute_trend(self, values: List[float]) -> float:
        """
        Compute linear trend (slope) for a series of values.
        
        Args:
            values: List of numeric values
            
        Returns:
            Trend slope
        """
        if len(values) < 2:
            return 0.0
        
        x = np.arange(len(values))
        y = np.array(values)
        
        # Simple linear regression
        slope = np.corrcoef(x, y)[0, 1] * (np.std(y) / np.std(x))
        return float(slope) if not np.isnan(slope) else 0.0