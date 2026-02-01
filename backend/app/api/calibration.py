"""
Calibration API Endpoints

Manages Sa (reference pitch) calibration profiles.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from app.database.connection import get_db
from app.database.models import CalibrationProfile

router = APIRouter()


# Pydantic schemas
class CalibrationCreate(BaseModel):
    """Schema for creating a calibration profile"""
    profile_name: str = Field(..., min_length=1, max_length=100)
    sa_frequency_hz: float = Field(..., gt=0, lt=2000)
    calibration_method: str = Field(..., pattern="^(manual|automatic)$")
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    is_default: bool = False
    notes: Optional[str] = None


class CalibrationResponse(BaseModel):
    """Schema for calibration profile response"""
    id: int
    profile_name: str
    sa_frequency_hz: float
    calibration_method: str
    confidence_score: Optional[float]
    is_default: bool
    notes: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


@router.post("/", response_model=CalibrationResponse, status_code=status.HTTP_201_CREATED)
async def create_calibration_profile(
    calibration_data: CalibrationCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new Sa calibration profile.
    
    If is_default is True, all other profiles will be set to non-default.
    """
    # If this is set as default, unset all other defaults
    if calibration_data.is_default:
        db.query(CalibrationProfile).update({"is_default": False})
    
    db_profile = CalibrationProfile(**calibration_data.model_dump())
    db.add(db_profile)
    db.commit()
    db.refresh(db_profile)
    return db_profile


@router.get("/", response_model=List[CalibrationResponse])
async def list_calibration_profiles(
    db: Session = Depends(get_db)
):
    """
    List all calibration profiles.
    """
    profiles = db.query(CalibrationProfile).order_by(
        CalibrationProfile.is_default.desc(),
        CalibrationProfile.created_at.desc()
    ).all()
    return profiles


@router.get("/default", response_model=CalibrationResponse)
async def get_default_calibration(
    db: Session = Depends(get_db)
):
    """
    Get the default calibration profile.
    """
    profile = db.query(CalibrationProfile).filter(
        CalibrationProfile.is_default == True
    ).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No default calibration profile found"
        )
    
    return profile


@router.patch("/{profile_id}/set-default", response_model=CalibrationResponse)
async def set_default_calibration(
    profile_id: int,
    db: Session = Depends(get_db)
):
    """
    Set a calibration profile as the default.
    """
    profile = db.query(CalibrationProfile).filter(
        CalibrationProfile.id == profile_id
    ).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Calibration profile with ID {profile_id} not found"
        )
    
    # Unset all other defaults
    db.query(CalibrationProfile).update({"is_default": False})
    
    # Set this profile as default
    profile.is_default = True
    db.commit()
    db.refresh(profile)
    return profile


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_calibration_profile(
    profile_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a calibration profile.
    
    Cannot delete the default profile unless another profile is set as default first.
    """
    profile = db.query(CalibrationProfile).filter(
        CalibrationProfile.id == profile_id
    ).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Calibration profile with ID {profile_id} not found"
        )
    
    if profile.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete the default calibration profile. Set another profile as default first."
        )
    
    db.delete(profile)
    db.commit()
    return None
