"""
Schema-free analytics API endpoints.

Provides analytics endpoints without Pydantic schemas,
using manual validation to avoid recursion issues.
"""

from datetime import datetime
from typing import Dict, Optional

from fastapi import APIRouter, HTTPException, Query

from ..core.logging_free import get_logger
from ..services.analytics_service_free import AnalyticsServiceFree
from .schemas_free import ValidationError, format_error_response, validate_uuid_string

logger = get_logger("api.analytics_free")

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/sessions/summary")
async def get_session_summary(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    raga: Optional[str] = Query(None, description="Filter by raga"),
) -> Dict:
    """
    Get session summary analytics.
    
    Args:
        start_date: Start date for analysis period
        end_date: End date for analysis period
        raga: Filter by specific raga
        
    Returns:
        Session summary statistics
    """
    try:
        # Build filters
        filters = {}
        if start_date:
            filters["start_date"] = start_date
        if end_date:
            filters["end_date"] = end_date
        if raga:
            filters["raga"] = raga
        
        # Get analytics using service
        analytics_service = AnalyticsServiceFree()
        summary = await analytics_service.get_session_summary(filters)
        
        return summary
        
    except Exception as e:
        logger.error(f"Error getting session summary: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get session summary")
        )


@router.get("/practice/trends")
async def get_practice_trends(
    period: str = Query("month", description="Analysis period (week/month/quarter/year)"),
    metric: str = Query("duration", description="Metric to analyze (duration/quality/consistency)"),
) -> Dict:
    """
    Get practice trend analytics.
    
    Args:
        period: Time period for trend analysis
        metric: Metric to analyze trends for
        
    Returns:
        Practice trend data
    """
    try:
        # Validate period
        valid_periods = ["week", "month", "quarter", "year"]
        if period not in valid_periods:
            raise ValidationError("period", f"Period must be one of: {', '.join(valid_periods)}")
        
        # Validate metric
        valid_metrics = ["duration", "quality", "consistency", "frequency"]
        if metric not in valid_metrics:
            raise ValidationError("metric", f"Metric must be one of: {', '.join(valid_metrics)}")
        
        # Get analytics using service
        analytics_service = AnalyticsServiceFree()
        trends = await analytics_service.get_practice_trends(period, metric)
        
        return trends
        
    except ValidationError as e:
        logger.warning(f"Validation error getting trends: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except Exception as e:
        logger.error(f"Error getting practice trends: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get practice trends")
        )


@router.get("/raga/distribution")
async def get_raga_distribution(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> Dict:
    """
    Get raga practice distribution analytics.
    
    Args:
        start_date: Start date for analysis period
        end_date: End date for analysis period
        
    Returns:
        Raga distribution data
    """
    try:
        # Build filters
        filters = {}
        if start_date:
            filters["start_date"] = start_date
        if end_date:
            filters["end_date"] = end_date
        
        # Get analytics using service
        analytics_service = AnalyticsServiceFree()
        distribution = await analytics_service.get_raga_distribution(filters)
        
        return distribution
        
    except Exception as e:
        logger.error(f"Error getting raga distribution: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get raga distribution")
        )


@router.get("/quality/analysis")
async def get_quality_analysis(
    raga: Optional[str] = Query(None, description="Filter by raga"),
    period: str = Query("month", description="Analysis period (week/month/quarter)"),
) -> Dict:
    """
    Get quality analysis over time.
    
    Args:
        raga: Filter by specific raga
        period: Time period for analysis
        
    Returns:
        Quality analysis data
    """
    try:
        # Validate period
        valid_periods = ["week", "month", "quarter"]
        if period not in valid_periods:
            raise ValidationError("period", f"Period must be one of: {', '.join(valid_periods)}")
        
        # Build filters
        filters = {"period": period}
        if raga:
            filters["raga"] = raga
        
        # Get analytics using service
        analytics_service = AnalyticsServiceFree()
        analysis = await analytics_service.get_quality_analysis(filters)
        
        return analysis
        
    except ValidationError as e:
        logger.warning(f"Validation error getting quality analysis: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except Exception as e:
        logger.error(f"Error getting quality analysis: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get quality analysis")
        )


@router.get("/consistency/metrics")
async def get_consistency_metrics(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> Dict:
    """
    Get practice consistency metrics.
    
    Args:
        start_date: Start date for analysis period
        end_date: End date for analysis period
        
    Returns:
        Consistency metrics
    """
    try:
        # Build filters
        filters = {}
        if start_date:
            filters["start_date"] = start_date
        if end_date:
            filters["end_date"] = end_date
        
        # Get analytics using service
        analytics_service = AnalyticsServiceFree()
        metrics = await analytics_service.get_consistency_metrics(filters)
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error getting consistency metrics: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get consistency metrics")
        )


@router.get("/session/{session_id}/detailed")
async def get_session_detailed_analytics(session_id: str) -> Dict:
    """
    Get detailed analytics for a specific session.
    
    Args:
        session_id: UUID of the session
        
    Returns:
        Detailed session analytics
    """
    try:
        # Validate UUID
        session_uuid = validate_uuid_string(session_id, "session_id")
        
        # Get analytics using service
        analytics_service = AnalyticsServiceFree()
        analytics = await analytics_service.get_session_detailed_analytics(str(session_uuid))
        
        if not analytics:
            raise HTTPException(
                status_code=404,
                detail=format_error_response("NotFound", f"Session {session_id} not found")
            )
        
        return analytics
        
    except ValidationError as e:
        logger.warning(f"Validation error getting session analytics: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session analytics for {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get session analytics")
        )