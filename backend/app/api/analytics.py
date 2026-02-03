"""
Analytics API endpoints for comprehensive practice insights and metrics.

Provides REST endpoints for accessing computed metrics, daily summaries,
trends, and consistency indices following the data model design.
"""

from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.connection import get_database_session
from ..services.analytics_service import AnalyticsService

logger = get_logger("api.analytics")

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/insights")
async def get_practice_insights(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_database_session)
) -> Dict:
    """
    Get comprehensive practice insights for a period.
    
    Args:
        days: Number of days to analyze (1-365)
        db: Database session
        
    Returns:
        Dictionary with comprehensive practice insights
    """
    try:
        analytics_service = AnalyticsService(db)
        insights = analytics_service.get_practice_insights(days)
        
        logger.info(f"Retrieved practice insights for {days} days")
        return insights
        
    except Exception as e:
        logger.error(f"Failed to get practice insights: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve practice insights")


@router.post("/sessions/{session_id}/metrics")
async def compute_session_metrics(
    session_id: UUID,
    algorithm: str = "basic_v1",
    force_recompute: bool = False,
    db: Session = Depends(get_database_session)
) -> Dict:
    """
    Compute or retrieve session metrics.
    
    Args:
        session_id: Session UUID
        algorithm: Computation algorithm to use
        force_recompute: Whether to recompute existing metrics
        db: Database session
        
    Returns:
        Computed session metrics
    """
    try:
        analytics_service = AnalyticsService(db)
        metrics = analytics_service.compute_session_metrics(
            session_id, algorithm, force_recompute
        )
        
        if not metrics:
            raise HTTPException(status_code=404, detail="Session not found")
        
        logger.info(f"Computed session metrics for {session_id}")
        return {
            "metrics_id": metrics.metrics_id,
            "session_id": metrics.session_id,
            "algorithm": metrics.computation_algorithm,
            "version": metrics.algorithm_version,
            "technical_score": metrics.technical_proficiency_score,
            "expression_score": metrics.musical_expression_score,
            "overall_score": metrics.overall_session_score,
            "stability": metrics.sustained_note_stability,
            "smoothness": metrics.transition_smoothness,
            "rhythm_consistency": metrics.rhythm_consistency,
            "computed_at": metrics.computed_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to compute session metrics for {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to compute session metrics")


@router.get("/sessions/{session_id}/metrics")
async def get_session_metrics(
    session_id: UUID,
    algorithm: Optional[str] = None,
    db: Session = Depends(get_database_session)
) -> List[Dict]:
    """
    Get all metrics for a session.
    
    Args:
        session_id: Session UUID
        algorithm: Optional algorithm filter
        db: Database session
        
    Returns:
        List of session metrics
    """
    try:
        analytics_service = AnalyticsService(db)
        
        if algorithm:
            metrics = analytics_service.metrics_repo.get_latest_by_session(session_id, algorithm)
            metrics_list = [metrics] if metrics else []
        else:
            metrics_list = analytics_service.metrics_repo.get_by_session_id(session_id)
        
        return [
            {
                "metrics_id": m.metrics_id,
                "algorithm": m.computation_algorithm,
                "version": m.algorithm_version,
                "technical_score": m.technical_proficiency_score,
                "expression_score": m.musical_expression_score,
                "overall_score": m.overall_session_score,
                "computed_at": m.computed_at.isoformat()
            }
            for m in metrics_list
        ]
        
    except Exception as e:
        logger.error(f"Failed to get session metrics for {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve session metrics")


@router.post("/daily-summaries/{date}")
async def compute_daily_summary(
    date: date,
    force_recompute: bool = False,
    db: Session = Depends(get_database_session)
) -> Dict:
    """
    Compute or retrieve daily practice summary.
    
    Args:
        date: Date to compute summary for (YYYY-MM-DD)
        force_recompute: Whether to recompute existing summary
        db: Database session
        
    Returns:
        Daily practice summary
    """
    try:
        analytics_service = AnalyticsService(db)
        summary = analytics_service.compute_daily_summary(date, force_recompute)
        
        if not summary:
            raise HTTPException(status_code=404, detail="No sessions found for date")
        
        logger.info(f"Computed daily summary for {date}")
        return {
            "summary_id": summary.summary_id,
            "date": summary.date.isoformat(),
            "total_minutes": summary.total_practice_minutes,
            "session_count": summary.session_count,
            "ragas_practiced": summary.primary_ragas_practiced,
            "avg_technical_score": summary.avg_technical_score,
            "avg_expression_score": summary.avg_musical_expression,
            "avg_satisfaction": summary.avg_satisfaction,
            "computed_at": summary.computed_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to compute daily summary for {date}: {e}")
        raise HTTPException(status_code=500, detail="Failed to compute daily summary")


@router.get("/daily-summaries")
async def get_daily_summaries(
    start_date: Optional[date] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date (YYYY-MM-DD)"),
    days: Optional[int] = Query(None, ge=1, le=365, description="Number of recent days"),
    db: Session = Depends(get_database_session)
) -> List[Dict]:
    """
    Get daily practice summaries.
    
    Args:
        start_date: Optional start date filter
        end_date: Optional end date filter  
        days: Optional number of recent days
        db: Database session
        
    Returns:
        List of daily summaries
    """
    try:
        analytics_service = AnalyticsService(db)
        
        if days:
            summaries = analytics_service.summary_repo.get_recent_summaries(days)
        elif start_date and end_date:
            summaries = analytics_service.summary_repo.get_date_range(start_date, end_date)
        else:
            # Default to last 30 days
            summaries = analytics_service.summary_repo.get_recent_summaries(30)
        
        return [
            {
                "date": s.date.isoformat(),
                "total_minutes": s.total_practice_minutes,
                "session_count": s.session_count,
                "avg_technical_score": s.avg_technical_score,
                "avg_satisfaction": s.avg_satisfaction
            }
            for s in summaries
        ]
        
    except Exception as e:
        logger.error(f"Failed to get daily summaries: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve daily summaries")


@router.post("/rolling-averages")
async def compute_rolling_averages(
    end_date: date,
    window_days: int = Query(30, ge=7, le=365, description="Rolling window size in days"),
    force_recompute: bool = False,
    db: Session = Depends(get_database_session)
) -> Dict:
    """
    Compute rolling averages for trend analysis.
    
    Args:
        end_date: End date of the rolling window
        window_days: Size of the rolling window (7-365 days)
        force_recompute: Whether to recompute existing averages
        db: Database session
        
    Returns:
        Rolling averages data
    """
    try:
        analytics_service = AnalyticsService(db)
        averages = analytics_service.compute_rolling_averages(
            end_date, window_days, force_recompute
        )
        
        if not averages:
            raise HTTPException(status_code=404, detail="Insufficient data for rolling averages")
        
        logger.info(f"Computed rolling averages for {end_date}, window {window_days}")
        return {
            "average_id": averages.average_id,
            "end_date": averages.end_date.isoformat(),
            "window_days": averages.window_days,
            "technical_trend": averages.technical_trend,
            "consistency_trend": averages.consistency_trend,
            "practice_frequency_trend": averages.practice_frequency_trend,
            "computed_at": averages.computed_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to compute rolling averages: {e}")
        raise HTTPException(status_code=500, detail="Failed to compute rolling averages")


@router.get("/rolling-averages")
async def get_rolling_averages(
    window_days: int = Query(30, ge=7, le=365, description="Rolling window size"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of records"),
    db: Session = Depends(get_database_session)
) -> List[Dict]:
    """
    Get rolling averages for a window size.
    
    Args:
        window_days: Rolling window size in days
        limit: Maximum number of records to return
        db: Database session
        
    Returns:
        List of rolling averages
    """
    try:
        analytics_service = AnalyticsService(db)
        averages = analytics_service.rolling_repo.get_by_window(window_days, limit=limit)
        
        return [
            {
                "end_date": a.end_date.isoformat(),
                "window_days": a.window_days,
                "technical_trend": a.technical_trend,
                "consistency_trend": a.consistency_trend,
                "practice_frequency_trend": a.practice_frequency_trend
            }
            for a in averages
        ]
        
    except Exception as e:
        logger.error(f"Failed to get rolling averages: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve rolling averages")


@router.post("/consistency-indices")
async def compute_consistency_indices(
    start_date: date,
    end_date: date,
    force_recompute: bool = False,
    db: Session = Depends(get_database_session)
) -> Dict:
    """
    Compute consistency indices for a period.
    
    Args:
        start_date: Start date of the period
        end_date: End date of the period
        force_recompute: Whether to recompute existing indices
        db: Database session
        
    Returns:
        Consistency indices data
    """
    try:
        if (end_date - start_date).days < 7:
            raise HTTPException(status_code=400, detail="Period must be at least 7 days")
        
        analytics_service = AnalyticsService(db)
        indices = analytics_service.compute_consistency_indices(
            start_date, end_date, force_recompute
        )
        
        if not indices:
            raise HTTPException(status_code=404, detail="No sessions found for period")
        
        logger.info(f"Computed consistency indices for {start_date} to {end_date}")
        return {
            "index_id": indices.index_id,
            "start_date": indices.start_date.isoformat(),
            "end_date": indices.end_date.isoformat(),
            "practice_frequency_score": indices.practice_frequency_score,
            "session_length_consistency": indices.session_length_consistency,
            "raga_focus_consistency": indices.raga_focus_consistency,
            "technical_consistency": indices.technical_consistency,
            "computed_at": indices.computed_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to compute consistency indices: {e}")
        raise HTTPException(status_code=500, detail="Failed to compute consistency indices")


@router.get("/trends/scores")
async def get_score_trends(
    days: int = Query(30, ge=7, le=365, description="Number of days to analyze"),
    algorithm: Optional[str] = Query(None, description="Algorithm filter"),
    db: Session = Depends(get_database_session)
) -> List[Dict]:
    """
    Get score trends over time.
    
    Args:
        days: Number of days to analyze
        algorithm: Optional algorithm filter
        db: Database session
        
    Returns:
        List of score trend data points
    """
    try:
        analytics_service = AnalyticsService(db)
        trends = analytics_service.metrics_repo.get_score_trends(days, algorithm)
        
        return trends
        
    except Exception as e:
        logger.error(f"Failed to get score trends: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve score trends")


@router.get("/trends/satisfaction")
async def get_satisfaction_trends(
    days: int = Query(30, ge=7, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_database_session)
) -> List[Dict]:
    """
    Get satisfaction trends over time.
    
    Args:
        days: Number of days to analyze
        db: Database session
        
    Returns:
        List of satisfaction trend data points
    """
    try:
        analytics_service = AnalyticsService(db)
        trends = analytics_service.assessment_repo.get_satisfaction_trends(days)
        
        return trends
        
    except Exception as e:
        logger.error(f"Failed to get satisfaction trends: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve satisfaction trends")


@router.get("/health/vocal-condition")
async def get_vocal_condition_stats(
    days: int = Query(30, ge=7, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_database_session)
) -> Dict:
    """
    Get vocal condition statistics.
    
    Args:
        days: Number of days to analyze
        db: Database session
        
    Returns:
        Vocal condition statistics
    """
    try:
        analytics_service = AnalyticsService(db)
        stats = analytics_service.assessment_repo.get_vocal_condition_stats(days)
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get vocal condition stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve vocal condition statistics")


@router.get("/breakthroughs")
async def get_breakthrough_moments(
    days: int = Query(90, ge=7, le=365, description="Number of days to look back"),
    db: Session = Depends(get_database_session)
) -> List[Dict]:
    """
    Get breakthrough moments from practice sessions.
    
    Args:
        days: Number of days to look back
        db: Database session
        
    Returns:
        List of breakthrough moments
    """
    try:
        analytics_service = AnalyticsService(db)
        breakthroughs = analytics_service.assessment_repo.get_breakthrough_moments(days)
        
        return breakthroughs
        
    except Exception as e:
        logger.error(f"Failed to get breakthrough moments: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve breakthrough moments")