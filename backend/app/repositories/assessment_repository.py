"""
Subjective assessment repository for data access operations.
"""

from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import and_, desc, func
from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.models import SubjectiveAssessment
from .base_repository import BaseRepository

logger = get_logger("repositories.assessment")


class SubjectiveAssessmentRepository(BaseRepository[SubjectiveAssessment, dict, dict]):
    """
    Repository for subjective assessment data access operations.
    
    Provides specialized queries for self-assessment and reflection data.
    """
    
    def __init__(self, db: Session):
        super().__init__(SubjectiveAssessment, db)
    
    def get_by_session_id(self, session_id: UUID) -> Optional[SubjectiveAssessment]:
        """
        Get subjective assessment for a session.
        
        Args:
            session_id: Session UUID
            
        Returns:
            Subjective assessment if found, None otherwise
        """
        try:
            return self.db.query(SubjectiveAssessment).filter(
                SubjectiveAssessment.session_id == session_id
            ).first()
        except Exception as e:
            logger.error(f"Failed to get subjective assessment for session {session_id}: {e}")
            raise
    
    def get_recent_assessments(self, days: int = 30) -> List[SubjectiveAssessment]:
        """
        Get recent subjective assessments.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of recent assessments
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            return self.db.query(SubjectiveAssessment).filter(
                SubjectiveAssessment.assessment_time >= cutoff_date
            ).order_by(desc(SubjectiveAssessment.assessment_time)).all()
        except Exception as e:
            logger.error(f"Failed to get recent subjective assessments (days={days}): {e}")
            raise
    
    def get_satisfaction_trends(self, days: int = 30) -> List[Dict]:
        """
        Get satisfaction trends over time.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of satisfaction trend data
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            results = self.db.query(
                SubjectiveAssessment.assessment_time,
                SubjectiveAssessment.musical_satisfaction,
                SubjectiveAssessment.concentration_level,
                SubjectiveAssessment.emotional_connection,
                SubjectiveAssessment.practice_motivation
            ).filter(
                SubjectiveAssessment.assessment_time >= cutoff_date
            ).order_by(SubjectiveAssessment.assessment_time).all()
            
            return [
                {
                    'date': result.assessment_time.date(),
                    'satisfaction': result.musical_satisfaction,
                    'concentration': result.concentration_level,
                    'emotional_connection': result.emotional_connection,
                    'motivation': result.practice_motivation
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Failed to get satisfaction trends: {e}")
            raise
    
    def get_vocal_condition_stats(self, days: int = 30) -> Dict:
        """
        Get vocal condition statistics.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with vocal condition statistics
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # Get vocal condition distribution
            condition_stats = self.db.query(
                SubjectiveAssessment.vocal_condition,
                func.count(SubjectiveAssessment.assessment_id).label('count')
            ).filter(
                SubjectiveAssessment.assessment_time >= cutoff_date,
                SubjectiveAssessment.vocal_condition.isnot(None)
            ).group_by(SubjectiveAssessment.vocal_condition).all()
            
            # Get average physical metrics
            physical_stats = self.db.query(
                func.avg(SubjectiveAssessment.breath_control_feeling).label('avg_breath_control'),
                func.avg(SubjectiveAssessment.throat_comfort).label('avg_throat_comfort'),
                func.avg(SubjectiveAssessment.physical_tension).label('avg_physical_tension')
            ).filter(
                SubjectiveAssessment.assessment_time >= cutoff_date
            ).first()
            
            return {
                'vocal_condition_distribution': [
                    {'condition': condition, 'count': count}
                    for condition, count in condition_stats
                ],
                'average_breath_control': float(physical_stats.avg_breath_control or 0),
                'average_throat_comfort': float(physical_stats.avg_throat_comfort or 0),
                'average_physical_tension': float(physical_stats.avg_physical_tension or 0)
            }
        except Exception as e:
            logger.error(f"Failed to get vocal condition stats: {e}")
            raise
    
    def get_breakthrough_moments(self, days: int = 90) -> List[Dict]:
        """
        Get breakthrough moments from recent assessments.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of breakthrough moment data
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            results = self.db.query(
                SubjectiveAssessment.assessment_time,
                SubjectiveAssessment.breakthrough_moments,
                SubjectiveAssessment.noted_improvements
            ).filter(
                SubjectiveAssessment.assessment_time >= cutoff_date,
                SubjectiveAssessment.breakthrough_moments.isnot(None),
                SubjectiveAssessment.breakthrough_moments != ''
            ).order_by(desc(SubjectiveAssessment.assessment_time)).all()
            
            return [
                {
                    'date': result.assessment_time.date(),
                    'breakthrough': result.breakthrough_moments,
                    'improvements': result.noted_improvements
                }
                for result in results
            ]
        except Exception as e:
            logger.error(f"Failed to get breakthrough moments: {e}")
            raise