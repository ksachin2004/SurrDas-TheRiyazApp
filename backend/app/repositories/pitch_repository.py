"""
Pitch contour repository for data access operations.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.models import PitchContour
from .base_repository import BaseRepository

logger = get_logger("repositories.pitch")


class PitchRepository(BaseRepository[PitchContour, dict, dict]):
    """
    Repository for pitch contour data access operations.
    
    Provides specialized queries for pitch analysis data while maintaining
    strict separation from business logic.
    """
    
    def __init__(self, db: Session):
        super().__init__(PitchContour, db)
    
    def get_by_contour_id(self, contour_id: UUID) -> Optional[PitchContour]:
        """
        Get pitch contour by contour_id UUID.
        
        Args:
            contour_id: Contour UUID
            
        Returns:
            Pitch contour if found, None otherwise
        """
        try:
            return self.db.query(PitchContour).filter(
                PitchContour.contour_id == contour_id
            ).first()
        except Exception as e:
            logger.error(f"Failed to get pitch contour by contour_id {contour_id}: {e}")
            raise
    
    def get_by_recording_id(self, recording_id: UUID) -> List[PitchContour]:
        """
        Get all pitch contours for a recording.
        
        Args:
            recording_id: Recording UUID
            
        Returns:
            List of pitch contours for the recording
        """
        try:
            return self.db.query(PitchContour).filter(
                PitchContour.recording_id == recording_id
            ).order_by(PitchContour.extracted_at.desc()).all()
        except Exception as e:
            logger.error(f"Failed to get pitch contours for recording {recording_id}: {e}")
            raise
    
    def get_by_algorithm(
        self, 
        algorithm: str, 
        version: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[PitchContour]:
        """
        Get pitch contours by extraction algorithm.
        
        Args:
            algorithm: Extraction algorithm name
            version: Optional algorithm version
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of pitch contours for the algorithm
        """
        try:
            query = self.db.query(PitchContour).filter(
                PitchContour.extraction_algorithm == algorithm
            )
            
            if version:
                query = query.filter(PitchContour.algorithm_version == version)
            
            return query.order_by(PitchContour.extracted_at.desc()).offset(skip).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get pitch contours by algorithm {algorithm}: {e}")
            raise
    
    def get_latest_by_recording(self, recording_id: UUID, algorithm: str) -> Optional[PitchContour]:
        """
        Get the latest pitch contour for a recording and algorithm.
        
        Args:
            recording_id: Recording UUID
            algorithm: Extraction algorithm name
            
        Returns:
            Latest pitch contour if found, None otherwise
        """
        try:
            return self.db.query(PitchContour).filter(
                PitchContour.recording_id == recording_id,
                PitchContour.extraction_algorithm == algorithm
            ).order_by(PitchContour.extracted_at.desc()).first()
        except Exception as e:
            logger.error(f"Failed to get latest pitch contour for recording {recording_id}, algorithm {algorithm}: {e}")
            raise
    
    def count_by_algorithm(self, algorithm: str, version: Optional[str] = None) -> int:
        """
        Count pitch contours by algorithm.
        
        Args:
            algorithm: Extraction algorithm name
            version: Optional algorithm version
            
        Returns:
            Number of pitch contours for the algorithm
        """
        try:
            query = self.db.query(PitchContour).filter(
                PitchContour.extraction_algorithm == algorithm
            )
            
            if version:
                query = query.filter(PitchContour.algorithm_version == version)
            
            return query.count()
        except Exception as e:
            logger.error(f"Failed to count pitch contours by algorithm {algorithm}: {e}")
            raise