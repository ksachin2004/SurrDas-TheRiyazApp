"""
Basic functionality test for Riyaz Tracker backend.

Tests core functionality including database operations and API endpoints.
This is a simple integration test to verify the system works correctly.
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.app.core import get_logger, settings
from backend.app.database import RiyazSession, get_session
from backend.app.core.enums import PracticeType

logger = get_logger("test.basic")


async def test_database_operations():
    """Test basic database operations."""
    logger.info("Testing database operations...")
    
    try:
        # Test session creation
        with get_session() as session:
            # Create a test riyaz session
            test_session = RiyazSession(
                date=datetime.now().date(),  # Use date() instead of datetime
                start_time=datetime.now(),
                duration_minutes=45,
                raga="Yaman",
                practice_type=PracticeType.AKAR,
                self_assessed_quality=4,
                fatigue_level=2,
                notes="Test session for system verification",
            )
            
            session.add(test_session)
            session.commit()
            
            session_id = test_session.session_id
            logger.info(f"Created test session: {session_id}")
            
            # Test session retrieval
            retrieved_session = session.query(RiyazSession).filter(
                RiyazSession.session_id == session_id
            ).first()
            
            if retrieved_session:
                logger.info(f"Successfully retrieved session: {retrieved_session.raga}")
            else:
                raise Exception("Failed to retrieve created session")
            
            # Test session listing
            try:
                all_sessions = session.query(RiyazSession).all()
                logger.info(f"Total sessions in database: {len(all_sessions)}")
            except Exception as e:
                logger.error(f"Error querying all sessions: {e}")
                raise
            
        logger.info("Database operations test passed")
        return True
        
    except Exception as e:
        logger.error(f"Database operations test failed: {e}")
        return False


async def test_configuration():
    """Test configuration loading and validation."""
    logger.info("Testing configuration...")
    
    try:
        # Test settings access
        logger.info(f"App name: {settings.app_name}")
        logger.info(f"App version: {settings.app_version}")
        logger.info(f"Database URL: {settings.database_url}")
        logger.info(f"Data root: {settings.data_root}")
        
        # Test directory creation
        settings.ensure_directories()
        
        # Verify directories exist
        required_dirs = [
            settings.data_root,
            settings.audio_root,
            settings.cache_root,
            settings.backup_root,
        ]
        
        for directory in required_dirs:
            if not directory.exists():
                raise Exception(f"Required directory does not exist: {directory}")
        
        logger.info("Configuration test passed")
        return True
        
    except Exception as e:
        logger.error(f"Configuration test failed: {e}")
        return False


async def main():
    """Run all basic functionality tests."""
    logger.info("Starting basic functionality tests...")
    
    tests = [
        ("Configuration", test_configuration),
        ("Database Operations", test_database_operations),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        logger.info(f"\n--- Running {test_name} Test ---")
        result = await test_func()
        results.append((test_name, result))
    
    # Summary
    logger.info("\n--- Test Results Summary ---")
    passed = 0
    failed = 0
    
    for test_name, result in results:
        status = "PASSED" if result else "FAILED"
        logger.info(f"{test_name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    logger.info(f"\nTotal: {len(results)} tests, {passed} passed, {failed} failed")
    
    if failed > 0:
        logger.error("Some tests failed!")
        sys.exit(1)
    else:
        logger.info("All tests passed!")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())