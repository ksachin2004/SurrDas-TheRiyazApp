"""
Analysis API Endpoints

Provides access to pitch, swar, and raga analysis results.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.database.connection import get_db
from app.database.models import PitchAnalysis, SwarAnalysis, RagaAnalysis

router = APIRouter()


# Pydantic schemas
class PitchAnalysisResponse(BaseModel):
    """Schema for pitch analysis response"""
    id: int
    session_id: int
    analysis_version: str
    algorithm_used: str
    mean_pitch_hz: Optional[float]
    pitch_stability_score: Optional[float]
    average_deviation_cents: Optional[float]
    drift_detected: bool
    drift_amount_cents: Optional[float]
    computed_at: datetime
    
    class Config:
        from_attributes = True


class SwarAnalysisResponse(BaseModel):
    """Schema for swar analysis response"""
    id: int
    session_id: int
    analysis_version: str
    total_swars_detected: Optional[int]
    precision_percentage: Optional[float]
    transition_smoothness_score: Optional[float]
    computed_at: datetime
    
    class Config:
        from_attributes = True


class RagaAnalysisResponse(BaseModel):
    """Schema for raga analysis response"""
    id: int
    session_id: int
    analysis_version: str
    raga_name: str
    grammar_compliance_score: Optional[float]
    vadi_emphasis_score: Optional[float]
    samvadi_emphasis_score: Optional[float]
    raga_purity_score: Optional[float]
    computed_at: datetime
    
    class Config:
        from_attributes = True


@router.get("/pitch/{session_id}", response_model=PitchAnalysisResponse)
async def get_pitch_analysis(
    session_id: int,
    db: Session = Depends(get_db)
):
    """
    Get pitch analysis for a specific session.
    Returns the most recent analysis version.
    """
    analysis = db.query(PitchAnalysis).filter(
        PitchAnalysis.session_id == session_id
    ).order_by(PitchAnalysis.computed_at.desc()).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No pitch analysis found for session {session_id}"
        )
    
    return analysis


@router.get("/swar/{session_id}", response_model=SwarAnalysisResponse)
async def get_swar_analysis(
    session_id: int,
    db: Session = Depends(get_db)
):
    """
    Get swar analysis for a specific session.
    Returns the most recent analysis version.
    """
    analysis = db.query(SwarAnalysis).filter(
        SwarAnalysis.session_id == session_id
    ).order_by(SwarAnalysis.computed_at.desc()).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No swar analysis found for session {session_id}"
        )
    
    return analysis


@router.get("/raga/{session_id}", response_model=RagaAnalysisResponse)
async def get_raga_analysis(
    session_id: int,
    db: Session = Depends(get_db)
):
    """
    Get raga analysis for a specific session.
    Returns the most recent analysis version.
    """
    analysis = db.query(RagaAnalysis).filter(
        RagaAnalysis.session_id == session_id
    ).order_by(RagaAnalysis.computed_at.desc()).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No raga analysis found for session {session_id}"
        )
    
    return analysis


@router.post("/recompute/{session_id}")
async def recompute_analysis(
    session_id: int,
    db: Session = Depends(get_db)
):
    """
    Trigger recomputation of all analysis for a session.
    
    This allows using updated algorithms on historical recordings.
    """
    # This would trigger background workers to recompute analysis
    # For now, return a placeholder response
    return {
        "message": f"Analysis recomputation queued for session {session_id}",
        "status": "queued"
    }
