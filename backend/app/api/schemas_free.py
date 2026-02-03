"""
Schema-free API validation using manual validation functions.

This module provides manual validation functions to replace Pydantic schemas,
avoiding the deep recursion issues with Pydantic 2.x on Windows systems.
"""

import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple, Union


class ValidationError(Exception):
    """Custom validation error for manual validation."""
    
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")


def validate_required_field(data: Dict[str, Any], field: str, field_type: type) -> Any:
    """Validate a required field exists and has correct type."""
    if field not in data:
        raise ValidationError(field, "Field is required")
    
    value = data[field]
    if value is None:
        raise ValidationError(field, "Field cannot be null")
    
    if not isinstance(value, field_type):
        raise ValidationError(field, f"Expected {field_type.__name__}, got {type(value).__name__}")
    
    return value


def validate_optional_field(data: Dict[str, Any], field: str, field_type: type) -> Optional[Any]:
    """Validate an optional field if present."""
    if field not in data:
        return None
    
    value = data[field]
    if value is None:
        return None
    
    if not isinstance(value, field_type):
        raise ValidationError(field, f"Expected {field_type.__name__}, got {type(value).__name__}")
    
    return value


def validate_string_length(value: str, field: str, min_length: int = None, max_length: int = None) -> str:
    """Validate string length constraints."""
    if min_length is not None and len(value) < min_length:
        raise ValidationError(field, f"String too short (minimum {min_length} characters)")
    
    if max_length is not None and len(value) > max_length:
        raise ValidationError(field, f"String too long (maximum {max_length} characters)")
    
    return value


def validate_number_range(value: Union[int, float], field: str, min_val: Union[int, float] = None, max_val: Union[int, float] = None) -> Union[int, float]:
    """Validate number range constraints."""
    if min_val is not None and value < min_val:
        raise ValidationError(field, f"Value too small (minimum {min_val})")
    
    if max_val is not None and value > max_val:
        raise ValidationError(field, f"Value too large (maximum {max_val})")
    
    return value


def validate_date_string(value: str, field: str) -> date:
    """Validate and parse date string."""
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError(field, "Invalid date format (expected YYYY-MM-DD)")


def validate_datetime_string(value: str, field: str) -> datetime:
    """Validate and parse datetime string."""
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise ValidationError(field, "Invalid datetime format (expected ISO format)")


def validate_uuid_string(value: str, field: str) -> uuid.UUID:
    """Validate and parse UUID string."""
    try:
        return uuid.UUID(value)
    except ValueError:
        raise ValidationError(field, "Invalid UUID format")


def validate_session_create(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate session creation data."""
    validated = {}
    
    # Required fields
    date_str = validate_required_field(data, "date", str)
    validated["date"] = validate_date_string(date_str, "date")
    
    # Validate date is not in future
    if validated["date"] > date.today():
        raise ValidationError("date", "Session date cannot be in the future")
    
    start_time_str = validate_required_field(data, "start_time", str)
    validated["start_time"] = validate_datetime_string(start_time_str, "start_time")
    
    duration = validate_required_field(data, "duration_minutes", int)
    validated["duration_minutes"] = validate_number_range(duration, "duration_minutes", 1, 480)
    
    raga = validate_required_field(data, "raga", str)
    validated["raga"] = validate_string_length(raga, "raga", 1, 50)
    
    validated["practice_type"] = validate_required_field(data, "practice_type", str)
    
    quality = validate_required_field(data, "self_assessed_quality", int)
    validated["self_assessed_quality"] = validate_number_range(quality, "self_assessed_quality", 1, 5)
    
    fatigue = validate_required_field(data, "fatigue_level", int)
    validated["fatigue_level"] = validate_number_range(fatigue, "fatigue_level", 1, 5)
    
    # Optional fields
    ref_sa = validate_optional_field(data, "reference_sa_hz", (int, float))
    if ref_sa is not None:
        validated["reference_sa_hz"] = validate_number_range(float(ref_sa), "reference_sa_hz", 100.0, 500.0)
    
    mood = validate_optional_field(data, "mood", str)
    if mood is not None:
        validated["mood"] = mood
    
    location = validate_optional_field(data, "practice_location", str)
    if location is not None:
        validated["practice_location"] = validate_string_length(location, "practice_location", max_length=50)
    
    notes = validate_optional_field(data, "notes", str)
    if notes is not None:
        validated["notes"] = notes
    
    goals = validate_optional_field(data, "goals_for_session", str)
    if goals is not None:
        validated["goals_for_session"] = goals
    
    achievements = validate_optional_field(data, "achievements_noted", str)
    if achievements is not None:
        validated["achievements_noted"] = achievements
    
    challenges = validate_optional_field(data, "challenges_faced", str)
    if challenges is not None:
        validated["challenges_faced"] = challenges
    
    return validated


def validate_session_update(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate session update data."""
    validated = {}
    
    # All fields are optional for updates
    if "date" in data and data["date"] is not None:
        date_val = validate_date_string(data["date"], "date")
        if date_val > date.today():
            raise ValidationError("date", "Session date cannot be in the future")
        validated["date"] = date_val
    
    if "start_time" in data and data["start_time"] is not None:
        validated["start_time"] = validate_datetime_string(data["start_time"], "start_time")
    
    if "duration_minutes" in data and data["duration_minutes"] is not None:
        duration = validate_required_field(data, "duration_minutes", int)
        validated["duration_minutes"] = validate_number_range(duration, "duration_minutes", 1, 480)
    
    if "raga" in data and data["raga"] is not None:
        raga = validate_required_field(data, "raga", str)
        validated["raga"] = validate_string_length(raga, "raga", 1, 50)
    
    if "practice_type" in data and data["practice_type"] is not None:
        validated["practice_type"] = validate_required_field(data, "practice_type", str)
    
    if "reference_sa_hz" in data and data["reference_sa_hz"] is not None:
        ref_sa = validate_required_field(data, "reference_sa_hz", (int, float))
        validated["reference_sa_hz"] = validate_number_range(float(ref_sa), "reference_sa_hz", 100.0, 500.0)
    
    if "self_assessed_quality" in data and data["self_assessed_quality"] is not None:
        quality = validate_required_field(data, "self_assessed_quality", int)
        validated["self_assessed_quality"] = validate_number_range(quality, "self_assessed_quality", 1, 5)
    
    if "fatigue_level" in data and data["fatigue_level"] is not None:
        fatigue = validate_required_field(data, "fatigue_level", int)
        validated["fatigue_level"] = validate_number_range(fatigue, "fatigue_level", 1, 5)
    
    # Optional string fields
    for field in ["mood", "practice_location", "notes", "goals_for_session", "achievements_noted", "challenges_faced"]:
        if field in data and data[field] is not None:
            value = validate_required_field(data, field, str)
            if field == "practice_location":
                validated[field] = validate_string_length(value, field, max_length=50)
            else:
                validated[field] = value
    
    return validated


def format_session_response(session_data: Dict[str, Any]) -> Dict[str, Any]:
    """Format session data for API response."""
    response = {}
    
    # Convert UUID to string
    if "session_id" in session_data:
        response["session_id"] = str(session_data["session_id"])
    
    # Convert dates to ISO format
    if "date" in session_data and session_data["date"]:
        if isinstance(session_data["date"], date):
            response["date"] = session_data["date"].isoformat()
        else:
            response["date"] = session_data["date"]
    
    if "start_time" in session_data and session_data["start_time"]:
        if isinstance(session_data["start_time"], datetime):
            response["start_time"] = session_data["start_time"].isoformat()
        else:
            response["start_time"] = session_data["start_time"]
    
    if "created_at" in session_data and session_data["created_at"]:
        if isinstance(session_data["created_at"], datetime):
            response["created_at"] = session_data["created_at"].isoformat()
        else:
            response["created_at"] = session_data["created_at"]
    
    if "updated_at" in session_data and session_data["updated_at"]:
        if isinstance(session_data["updated_at"], datetime):
            response["updated_at"] = session_data["updated_at"].isoformat()
        else:
            response["updated_at"] = session_data["updated_at"]
    
    # Copy other fields as-is
    for field in ["duration_minutes", "raga", "practice_type", "reference_sa_hz", 
                  "self_assessed_quality", "fatigue_level", "mood", "practice_location",
                  "notes", "goals_for_session", "achievements_noted", "challenges_faced"]:
        if field in session_data:
            response[field] = session_data[field]
    
    return response


def format_audio_response(audio_data: Dict[str, Any]) -> Dict[str, Any]:
    """Format audio data for API response."""
    response = {}
    
    # Convert UUIDs to strings
    for field in ["recording_id", "session_id"]:
        if field in audio_data and audio_data[field]:
            response[field] = str(audio_data[field])
    
    # Convert datetime to ISO format
    if "uploaded_at" in audio_data and audio_data["uploaded_at"]:
        if isinstance(audio_data["uploaded_at"], datetime):
            response["uploaded_at"] = audio_data["uploaded_at"].isoformat()
        else:
            response["uploaded_at"] = audio_data["uploaded_at"]
    
    # Copy other fields as-is
    for field in ["take_number", "file_path", "original_filename", "duration_seconds",
                  "sample_rate", "channels", "bit_depth", "file_size_bytes", "checksum",
                  "format", "integrity_verified"]:
        if field in audio_data:
            response[field] = audio_data[field]
    
    return response


def format_error_response(error_type: str, message: str, details: Dict[str, Any] = None) -> Dict[str, Any]:
    """Format error response."""
    return {
        "error": error_type,
        "message": message,
        "details": details or {},
        "timestamp": datetime.utcnow().isoformat()
    }