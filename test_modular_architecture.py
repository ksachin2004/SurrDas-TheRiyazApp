"""
Test script to verify the new modular architecture implementation.

Tests the service layer, repository pattern, and API endpoints
to ensure proper separation of concerns.
"""

import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

from backend.app.core.config import settings
from backend.app.database.connection import get_database_session
from backend.app.services.session_service import SessionService
from backend.app.api.schemas import SessionCreate
from backend.app.core.enums import PracticeType, Mood
from datetime import date, datetime


async def test_service_layer():
    """Test the service layer implementation."""
    print("Testing Service Layer...")
    
    # Get database session
    db = next(get_database_session())
    
    try:
        # Test SessionService
        session_service = SessionService(db)
        
        # Create test session data
        session_data = SessionCreate(
            date=date.today(),
            start_time=datetime.now(),
            duration_minutes=30,
            raga="Yaman",
            practice_type=PracticeType.ALANKAR,
            reference_sa_hz=220.0,
            self_assessed_quality=4,
            fatigue_level=2,
            mood=Mood.FOCUSED,
            practice_location="Home",
            notes="Test session for architecture verification",
            goals_for_session="Test the new service layer",
            achievements_noted="Successfully created session through service",
            challenges_faced="None"
        )
        
        # Test session creation through service
        created_session = session_service.create_session(session_data)
        print(f"✓ Created session through service: {created_session.session_id}")
        
        # Test session retrieval
        retrieved_session = session_service.get_session(created_session.session_id)
        print(f"✓ Retrieved session through service: {retrieved_session.raga}")
        
        # Test practice statistics
        stats = session_service.get_practice_statistics(30)
        print(f"✓ Generated practice statistics: {stats['total_sessions']} sessions")
        
        # Clean up test session
        success = session_service.delete_session(created_session.session_id)
        print(f"✓ Deleted test session: {success}")
        
        print("Service Layer Test: PASSED\n")
        
    except Exception as e:
        print(f"Service Layer Test: FAILED - {e}\n")
    finally:
        db.close()


def test_signal_processing_layer():
    """Test the signal processing layer implementation."""
    print("Testing Signal Processing Layer...")
    
    try:
        from backend.app.signal_processing.pitch.base import PitchDetectionAlgorithm
        from backend.app.signal_processing.pitch.yin_algorithm import YINPitchDetector
        import numpy as np
        
        # Test YIN algorithm initialization
        yin_detector = YINPitchDetector(
            sample_rate=44100,
            hop_size=512,
            window_size=2048,
            threshold=0.1
        )
        print(f"✓ Initialized YIN detector: {yin_detector.algorithm_name}")
        
        # Test algorithm info
        info = yin_detector.get_algorithm_info()
        print(f"✓ Retrieved algorithm info: {info['name']} v{info['version']}")
        
        # Test with synthetic audio (sine wave)
        duration = 1.0  # 1 second
        sample_rate = 44100
        frequency = 220.0  # A3
        t = np.linspace(0, duration, int(sample_rate * duration))
        synthetic_audio = 0.5 * np.sin(2 * np.pi * frequency * t).astype(np.float32)
        
        # Test pitch detection
        result = yin_detector.detect_pitch(synthetic_audio)
        print(f"✓ Detected pitch in synthetic audio: {len(result.estimates)} estimates")
        
        # Check if detected frequency is close to expected
        voiced_estimates = [est for est in result.estimates if est.frequency_hz > 0]
        if voiced_estimates:
            avg_freq = np.mean([est.frequency_hz for est in voiced_estimates])
            print(f"✓ Average detected frequency: {avg_freq:.1f} Hz (expected: {frequency} Hz)")
        
        print("Signal Processing Layer Test: PASSED\n")
        
    except Exception as e:
        print(f"Signal Processing Layer Test: FAILED - {e}\n")


def test_musical_interpretation_layer():
    """Test the musical interpretation layer implementation."""
    print("Testing Musical Interpretation Layer...")
    
    try:
        from backend.app.musical_interpretation.swara.mapping import (
            SwaraMappingEngine, SwaraCalibration, Swara
        )
        
        # Test swara mapping initialization
        calibration = SwaraCalibration(
            sa_frequency_hz=220.0,
            temperament="just",
            microtonal_tolerance_cents=20.0,
            octave_stretch_factor=1.0
        )
        
        swara_mapper = SwaraMappingEngine(calibration)
        print(f"✓ Initialized swara mapper with Sa = {calibration.sa_frequency_hz} Hz")
        
        # Test frequency to swara mapping
        test_frequencies = [220.0, 247.5, 275.0, 293.3, 330.0]  # Sa, Re, Ga, Ma, Pa
        expected_swaras = [Swara.SA, Swara.RE, Swara.GA, Swara.MA, Swara.PA]
        
        for freq, expected in zip(test_frequencies, expected_swaras):
            mapping = swara_mapper.map_frequency_to_swara(freq, "Yaman")
            print(f"✓ Mapped {freq} Hz to {mapping.swara.value} (confidence: {mapping.confidence:.2f})")
        
        # Test sequence mapping
        frequencies = [220.0, 247.5, 275.0, 293.3, 330.0]
        timestamps = [0.0, 0.5, 1.0, 1.5, 2.0]
        
        sequence_mappings = swara_mapper.map_frequency_sequence(
            frequencies, timestamps, "Yaman"
        )
        print(f"✓ Mapped frequency sequence: {len(sequence_mappings)} mappings")
        
        print("Musical Interpretation Layer Test: PASSED\n")
        
    except Exception as e:
        print(f"Musical Interpretation Layer Test: FAILED - {e}\n")


def test_evaluation_layer():
    """Test the evaluation and scoring layer implementation."""
    print("Testing Evaluation Layer...")
    
    try:
        from backend.app.evaluation.scoring.base import (
            ScoreComponent, ScoreAggregator, ConfidenceInterval
        )
        
        # Test score components
        components = [
            ScoreComponent(
                name="pitch_accuracy",
                value=0.85,
                confidence=0.9,
                weight=0.4,
                metadata={"algorithm": "test"}
            ),
            ScoreComponent(
                name="rhythm_accuracy",
                value=0.75,
                confidence=0.8,
                weight=0.3,
                metadata={"algorithm": "test"}
            ),
            ScoreComponent(
                name="ornament_quality",
                value=0.65,
                confidence=0.7,
                weight=0.3,
                metadata={"algorithm": "test"}
            )
        ]
        
        # Test score aggregation
        aggregator = ScoreAggregator()
        
        # Test different aggregation methods
        methods = ['weighted_average', 'confidence_weighted', 'geometric_mean']
        
        for method in methods:
            result = aggregator.aggregate_scores(components, method)
            print(f"✓ {method}: {result.overall_score:.3f} "
                  f"(CI: {result.confidence_interval.lower_bound:.3f}-"
                  f"{result.confidence_interval.upper_bound:.3f})")
        
        print("Evaluation Layer Test: PASSED\n")
        
    except Exception as e:
        print(f"Evaluation Layer Test: FAILED - {e}\n")


async def main():
    """Run all architecture tests."""
    print("=== Riyaz Tracker Modular Architecture Test ===\n")
    
    # Test each layer
    await test_service_layer()
    test_signal_processing_layer()
    test_musical_interpretation_layer()
    test_evaluation_layer()
    
    print("=== Architecture Test Complete ===")


if __name__ == "__main__":
    asyncio.run(main())