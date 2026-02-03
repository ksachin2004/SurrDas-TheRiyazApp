"""
Core configuration management for Riyaz Tracker.

Centralizes all application settings with validation and environment variable support.
Ensures required directories exist and configuration is valid on startup.
"""

import os
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration with validation and environment variable support."""
    
    # Application Settings
    app_name: str = Field(default="Riyaz Tracker", description="Application name")
    app_version: str = Field(default="1.0.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode flag")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Database Configuration
    database_url: str = Field(
        default="sqlite:///./data/database/riyaz_tracker.db",
        description="Database connection URL"
    )
    
    # Data Directories
    data_root: Path = Field(default=Path("./data"), description="Root data directory")
    audio_root: Path = Field(default=Path("./data/audio"), description="Audio files directory")
    cache_root: Path = Field(default=Path("./data/cache"), description="Cache directory")
    backup_root: Path = Field(default=Path("./data/backups"), description="Backup directory")
    
    # Audio Processing Settings
    sample_rate: int = Field(default=22050, description="Audio sample rate for analysis")
    audio_format: str = Field(default="wav", description="Audio file format")
    max_session_duration_minutes: int = Field(
        default=180, description="Maximum session duration in minutes"
    )
    
    # Analysis Settings
    pitch_detection_algorithms: List[str] = Field(
        default=["pyin", "yin", "autocorr"], description="Pitch detection algorithms to use"
    )
    default_sa_frequency: float = Field(
        default=220.0, description="Default Sa reference frequency in Hz"
    )
    confidence_threshold: float = Field(
        default=0.6, description="Minimum confidence threshold for analysis"
    )
    
    # System Settings
    max_concurrent_analysis: int = Field(
        default=2, description="Maximum concurrent analysis processes"
    )
    cache_retention_days: int = Field(
        default=90, description="Cache retention period in days"
    )
    backup_retention_days: int = Field(
        default=365, description="Backup retention period in days"
    )
    
    @field_validator("pitch_detection_algorithms", mode="before")
    @classmethod
    def parse_algorithms_list(cls, v):
        """Parse comma-separated string into list."""
        if isinstance(v, str):
            return [alg.strip() for alg in v.split(",")]
        return v
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is supported."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of: {valid_levels}")
        return v.upper()
    
    @field_validator("audio_format")
    @classmethod
    def validate_audio_format(cls, v: str) -> str:
        """Validate audio format is supported."""
        valid_formats = ["wav", "flac", "m4a"]
        if v.lower() not in valid_formats:
            raise ValueError(f"Audio format must be one of: {valid_formats}")
        return v.lower()
    
    @field_validator("confidence_threshold")
    @classmethod
    def validate_confidence_threshold(cls, v: float) -> float:
        """Validate confidence threshold is in valid range."""
        if not 0.0 <= v <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        return v
    
    @field_validator("default_sa_frequency")
    @classmethod
    def validate_sa_frequency(cls, v: float) -> float:
        """Validate Sa frequency is in reasonable vocal range."""
        if not 80.0 <= v <= 400.0:
            raise ValueError("Sa frequency must be between 80.0 and 400.0 Hz")
        return v
    
    def ensure_directories(self) -> None:
        """Create required directories if they don't exist."""
        directories = [
            self.data_root,
            self.audio_root,
            self.cache_root,
            self.backup_root,
            self.data_root / "database",
            self.audio_root / "raw",
            self.audio_root / "cleaned",
            self.audio_root / "metadata",
            self.cache_root / "pitch_curves",
            self.cache_root / "feature_vectors",
            self.cache_root / "spectrograms",
            self.backup_root / "full",
            self.backup_root / "incremental",
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()