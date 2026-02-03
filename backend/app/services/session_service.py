"""
Session service for business logic and orchestration.
"""

from datetime import date, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..api.schemas import SessionCreate, SessionResponse, SessionUpdate
from ..core import get_logger
from ..database.models import RiyazSession
from ..repositories.session_repository import SessionRepository

logger = get_logger("services.session")


class SessionService:
    """
    Service for session business logic and orchestration.
    
    Handles complex business operations, validation, and coordination
    between different layers while maintaining strict separation of concerns.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.session_repository = SessionRepository(db)
    
    def create_session(self, session_data: SessionCreate) -> SessionResponse:
        """
        Create a new practice session with business validation.
        
        Args:
            session_data: Session creation data
            
        Returns:
            Created session response
            
        Raises:
            ValueError: If business validation fails
        """
        try:
            # Business validation
            self._validate_session_creation(session_data)
            
            # Create session through repository
            session = self.session_repository.create(session_data)
            
            logger.info(
                f"Created session: {session.session_id} "
                f"(raga: {session.raga}, duration: {session.duration_minutes}min)",
                extra={"session_id": str(session.session_id)}
            )
            
            return SessionResponse.model_validate(session)
        except Exception as e:
            logger.error(f"Failed to create session: {e}")
            raise
    
    def get_session(self, session_id: UUID) -> Optional[SessionResponse]:
        """
        Get session by ID.
        
        Args:
            session_id: Session UUID
            
        Returns:
            Session response if found, None otherwise
        """
        try:
            session = self.session_repository.get_by_session_id(session_id)
            if session:
                return SessionResponse.model_validate(session)
            return None
        except Exception as e:
            logger.error(f"Failed to get session {session_id}: {e}")
            raise
    
    def get_sessions(
        self,
        skip: int = 0,
        limit: int = 100,
        raga: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[SessionResponse]:
        """
        Get sessions with optional filtering.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            raga: Optional raga filter
            start_date: Optional start date filter
            end_date: Optional end date filter
            
        Returns:
            List of session responses
        """
        try:
            sessions = []
            
            if start_date and end_date:
                sessions = self.session_repository.get_sessions_by_date_range(
                    start_date, end_date, skip, limit
                )
            elif raga:
                sessions = self.session_repository.get_sessions_by_raga(
                    raga, skip, limit
                )
            else:
                sessions = self.session_repository.get_all(skip, limit)
            
            return [SessionResponse.model_validate(session) for session in sessions]
        except Exception as e:
            logger.error(f"Failed to get sessions: {e}")
            raise
    
    def update_session(
        self, 
        session_id: UUID, 
        session_update: SessionUpdate
    ) -> Optional[SessionResponse]:
        """
        Update existing session.
        
        Args:
            session_id: Session UUID
            session_update: Update data
            
        Returns:
            Updated session response if found, None otherwise
        """
        try:
            session = self.session_repository.get_by_session_id(session_id)
            if not session:
                return None
            
            # Business validation for updates
            self._validate_session_update(session, session_update)
            
            updated_session = self.session_repository.update(session, session_update)
            
            logger.info(
                f"Updated session: {session_id}",
                extra={"session_id": str(session_id)}
            )
            
            return SessionResponse.model_validate(updated_session)
        except Exception as e:
            logger.error(f"Failed to update session {session_id}: {e}")
            raise
    
    def delete_session(self, session_id: UUID) -> bool:
        """
        Delete session.
        
        Args:
            session_id: Session UUID
            
        Returns:
            True if deleted successfully, False if not found
        """
        try:
            session = self.session_repository.get_by_session_id(session_id)
            if not session:
                return False
            
            # Business validation for deletion
            self._validate_session_deletion(session)
            
            success = self.session_repository.delete(session)
            
            if success:
                logger.info(
                    f"Deleted session: {session_id}",
                    extra={"session_id": str(session_id)}
                )
            
            return success
        except Exception as e:
            logger.error(f"Failed to delete session {session_id}: {e}")
            raise
    
    def get_practice_statistics(self, days: int = 30) -> Dict[str, any]:
        """
        Get comprehensive practice statistics.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with practice statistics including streak calculation
        """
        try:
            # Get basic statistics from repository
            stats = self.session_repository.get_practice_statistics(days)
            
            # Calculate practice streak (business logic)
            streak_days = self._calculate_practice_streak()
            stats['current_streak_days'] = streak_days
            
            # Calculate consistency metrics (business logic)
            consistency = self._calculate_practice_consistency(days)
            stats.update(consistency)
            
            logger.info(f"Generated practice statistics for {days} days")
            return stats
        except Exception as e:
            logger.error(f"Failed to get practice statistics: {e}")
            raise
    
    def _validate_session_creation(self, session_data: SessionCreate) -> None:
        """
        Validate session creation business rules.
        
        Args:
            session_data: Session creation data
            
        Raises:
            ValueError: If validation fails
        """
        # Business rule: Session date cannot be in the future
        if session_data.date > date.today():
            raise ValueError("Session date cannot be in the future")
        
        # Business rule: Duration must be reasonable (1-480 minutes)
        if not (1 <= session_data.duration_minutes <= 480):
            raise ValueError("Session duration must be between 1 and 480 minutes")
        
        # Business rule: Reference Sa must be in reasonable range (100-500 Hz)
        if session_data.reference_sa_hz and not (100 <= session_data.reference_sa_hz <= 500):
            raise ValueError("Reference Sa frequency must be between 100 and 500 Hz")
    
    def _validate_session_update(
        self, 
        session: RiyazSession, 
        session_update: SessionUpdate
    ) -> None:
        """
        Validate session update business rules.
        
        Args:
            session: Existing session
            session_update: Update data
            
        Raises:
            ValueError: If validation fails
        """
        # Apply same creation validation rules to updates
        if hasattr(session_update, 'date') and session_update.date:
            if session_update.date > date.today():
                raise ValueError("Session date cannot be in the future")
        
        if hasattr(session_update, 'duration_minutes') and session_update.duration_minutes:
            if not (1 <= session_update.duration_minutes <= 480):
                raise ValueError("Session duration must be between 1 and 480 minutes")
        
        if hasattr(session_update, 'reference_sa_hz') and session_update.reference_sa_hz:
            if not (100 <= session_update.reference_sa_hz <= 500):
                raise ValueError("Reference Sa frequency must be between 100 and 500 Hz")
    
    def _validate_session_deletion(self, session: RiyazSession) -> None:
        """
        Validate session deletion business rules.
        
        Args:
            session: Session to delete
            
        Raises:
            ValueError: If validation fails
        """
        # Business rule: Cannot delete sessions with associated audio recordings
        # This would be implemented when audio relationships are established
        pass
    
    def _calculate_practice_streak(self) -> int:
        """
        Calculate current practice streak in days.
        
        Returns:
            Number of consecutive days with practice sessions
        """
        try:
            session_dates = self.session_repository.get_session_dates_for_streak()
            
            if not session_dates:
                return 0
            
            # Check if there's a session today or yesterday
            today = date.today()
            yesterday = today - timedelta(days=1)
            
            if session_dates[0] not in [today, yesterday]:
                return 0
            
            # Count consecutive days
            streak_days = 0
            current_date = today
            
            for session_date in session_dates:
                expected_date = current_date - timedelta(days=streak_days)
                if session_date == expected_date:
                    streak_days += 1
                else:
                    break
            
            return streak_days
        except Exception as e:
            logger.error(f"Failed to calculate practice streak: {e}")
            return 0
    
    def _calculate_practice_consistency(self, days: int) -> Dict[str, any]:
        """
        Calculate practice consistency metrics.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary with consistency metrics
        """
        try:
            recent_sessions = self.session_repository.get_recent_sessions(days)
            
            if not recent_sessions:
                return {
                    'consistency_percentage': 0.0,
                    'average_sessions_per_day': 0.0
                }
            
            # Calculate consistency percentage
            unique_practice_days = len(set(session.date for session in recent_sessions))
            consistency_percentage = (unique_practice_days / days) * 100
            
            # Calculate average sessions per day
            avg_sessions_per_day = len(recent_sessions) / days
            
            return {
                'consistency_percentage': round(consistency_percentage, 1),
                'average_sessions_per_day': round(avg_sessions_per_day, 2)
            }
        except Exception as e:
            logger.error(f"Failed to calculate practice consistency: {e}")
            return {
                'consistency_percentage': 0.0,
                'average_sessions_per_day': 0.0
            }