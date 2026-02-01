"""
Database initialization script for Riyaz Tracker.

Creates initial database schema and populates reference data including
common ragas and default user profile.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from backend.app.core import get_logger, settings
from backend.app.database import Base, RagaReference, UserProfile, engine, get_session

logger = get_logger("scripts.init_db")


def create_schema() -> None:
    """Create database schema and tables."""
    logger.info("Creating database schema...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema created successfully")


def populate_raga_reference() -> None:
    """Populate database with common raga reference data."""
    logger.info("Populating raga reference data...")
    
    ragas = [
        {
            "name": "Yaman",
            "aroha_swaras": "Sa Re Ga Ma# Pa Dha Ni Sa",
            "avaroha_swaras": "Sa Ni Dha Pa Ma# Ga Re Sa",
            "vadi": "Ga",
            "samvadi": "Ni",
            "varjya_swaras": None,
            "time_of_day": "evening",
            "mood_character": "romantic",
            "typical_tempo_range_min": 60,
            "typical_tempo_range_max": 120,
            "description": "Evening raga with tivra Ma, peaceful and romantic character",
        },
        {
            "name": "Bhairav",
            "aroha_swaras": "Sa Re♭ Ga Ma Pa Dha♭ Ni Sa",
            "avaroha_swaras": "Sa Ni Dha♭ Pa Ma Ga Re♭ Sa",
            "vadi": "Dha♭",
            "samvadi": "Re♭",
            "varjya_swaras": None,
            "time_of_day": "morning",
            "mood_character": "serious",
            "typical_tempo_range_min": 40,
            "typical_tempo_range_max": 80,
            "description": "Morning raga with komal Re and Dha, serious and devotional",
        },
        {
            "name": "Bhimpalasi",
            "aroha_swaras": "Sa Ga Ma Pa Ni Sa",
            "avaroha_swaras": "Sa Ni Dha Pa Ma Ga Re Sa",
            "vadi": "Ma",
            "samvadi": "Sa",
            "varjya_swaras": "Re, Dha (in aroha)",
            "time_of_day": "afternoon",
            "mood_character": "contemplative",
            "typical_tempo_range_min": 50,
            "typical_tempo_range_max": 100,
            "description": "Afternoon raga, contemplative with characteristic Ma emphasis",
        },
        {
            "name": "Todi",
            "aroha_swaras": "Sa Re♭ Ga♭ Ma# Pa Dha♭ Ni Sa",
            "avaroha_swaras": "Sa Ni Dha♭ Pa Ma# Ga♭ Re♭ Sa",
            "vadi": "Dha♭",
            "samvadi": "Ga♭",
            "varjya_swaras": None,
            "time_of_day": "morning",
            "mood_character": "devotional",
            "typical_tempo_range_min": 40,
            "typical_tempo_range_max": 90,
            "description": "Morning raga with komal Re, Ga, Dha and tivra Ma, deeply devotional",
        },
        {
            "name": "Malkauns",
            "aroha_swaras": "Sa Ga♭ Ma Dha♭ Ni Sa",
            "avaroha_swaras": "Sa Ni Dha♭ Ma Ga♭ Sa",
            "vadi": "Ma",
            "samvadi": "Sa",
            "varjya_swaras": "Re, Pa",
            "time_of_day": "night",
            "mood_character": "serious",
            "typical_tempo_range_min": 30,
            "typical_tempo_range_max": 70,
            "description": "Pentatonic night raga, serious and meditative, omits Re and Pa",
        },
    ]
    
    with get_session() as session:
        for raga_data in ragas:
            # Check if raga already exists
            existing = session.query(RagaReference).filter(
                RagaReference.name == raga_data["name"]
            ).first()
            
            if not existing:
                raga = RagaReference(**raga_data)
                session.add(raga)
                logger.info(f"Added raga: {raga_data['name']}")
            else:
                logger.info(f"Raga {raga_data['name']} already exists, skipping")
    
    logger.info("Raga reference data populated successfully")


def create_default_user_profile() -> None:
    """Create default user profile for single-user system."""
    logger.info("Creating default user profile...")
    
    with get_session() as session:
        # Check if user profile already exists
        existing_user = session.query(UserProfile).first()
        
        if not existing_user:
            user_profile = UserProfile(
                name="Riyaz Practitioner",
                default_sa_frequency_hz=settings.default_sa_frequency,
                confidence_threshold=settings.confidence_threshold,
                enable_fatigue_detection=True,
            )
            session.add(user_profile)
            logger.info("Default user profile created")
        else:
            logger.info("User profile already exists, skipping")
    
    logger.info("User profile setup completed")


def main() -> None:
    """Main initialization function."""
    try:
        logger.info("Starting database initialization...")
        
        # Ensure data directories exist
        settings.ensure_directories()
        
        # Create schema
        create_schema()
        
        # Populate reference data
        populate_raga_reference()
        
        # Create default user profile
        create_default_user_profile()
        
        logger.info("Database initialization completed successfully")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()