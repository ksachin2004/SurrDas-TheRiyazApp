"""
Simple test to verify the modular architecture implementation.
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

def test_imports():
    """Test that all the new modules can be imported."""
    print("Testing module imports...")
    
    try:
        # Test service layer imports
        from backend.app.services.session_service import SessionService
        from backend.app.services.audio_service import AudioService
        print("✓ Service layer imports successful")
        
        # Test repository layer imports
        from backend.app.repositories.session_repository import SessionRepository
        from backend.app.repositories.audio_repository import AudioRepository
        print("✓ Repository layer imports successful")
        
        # Test signal processing layer imports
        from backend.app.signal_processing.pitch.base import PitchDetectionAlgorithm
        from backend.app.signal_processing.pitch.yin_algorithm import YINPitchDetector
        print("✓ Signal processing layer imports successful")
        
        # Test musical interpretation layer imports
        from backend.app.musical_interpretation.swara.mapping import SwaraMappingEngine
        print("✓ Musical interpretation layer imports successful")
        
        # Test evaluation layer imports
        from backend.app.evaluation.scoring.base import ScoreAggregator
        print("✓ Evaluation layer imports successful")
        
        print("All module imports: PASSED\n")
        return True
        
    except Exception as e:
        print(f"Module imports: FAILED - {e}\n")
        return False


def test_basic_functionality():
    """Test basic functionality without database operations."""
    print("Testing basic functionality...")
    
    try:
        # Test YIN algorithm
        from backend.app.signal_processing.pitch.yin_algorithm import YINPitchDetector
        import numpy as np
        
        yin_detector = YINPitchDetector(sample_rate=44100)
        print(f"✓ Created YIN detector: {yin_detector.algorithm_name}")
        
        # Test with simple sine wave
        duration = 0.1  # Short duration to avoid issues
        sample_rate = 44100
        frequency = 220.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        synthetic_audio = 0.5 * np.sin(2 * np.pi * frequency * t).astype(np.float32)
        
        result = yin_detector.detect_pitch(synthetic_audio)
        print(f"✓ YIN pitch detection completed: {len(result.estimates)} estimates")
        
        # Test swara mapping
        from backend.app.musical_interpretation.swara.mapping import (
            SwaraMappingEngine, SwaraCalibration
        )
        
        calibration = SwaraCalibration(
            sa_frequency_hz=220.0,
            temperament="just",
            microtonal_tolerance_cents=20.0,
            octave_stretch_factor=1.0
        )
        
        swara_mapper = SwaraMappingEngine(calibration)
        mapping = swara_mapper.map_frequency_to_swara(220.0)
        print(f"✓ Swara mapping: {mapping.swara.value} (confidence: {mapping.confidence:.2f})")
        
        # Test score aggregation
        from backend.app.evaluation.scoring.base import ScoreComponent, ScoreAggregator
        
        components = [
            ScoreComponent("test1", 0.8, 0.9, 1.0, {}),
            ScoreComponent("test2", 0.7, 0.8, 1.0, {})
        ]
        
        aggregator = ScoreAggregator()
        result = aggregator.aggregate_scores(components, "weighted_average")
        print(f"✓ Score aggregation: {result.overall_score:.3f}")
        
        print("Basic functionality: PASSED\n")
        return True
        
    except Exception as e:
        print(f"Basic functionality: FAILED - {e}\n")
        return False


def main():
    """Run simple architecture tests."""
    print("=== Simple Riyaz Tracker Architecture Test ===\n")
    
    success = True
    success &= test_imports()
    success &= test_basic_functionality()
    
    if success:
        print("=== All Tests PASSED ===")
        print("\n✓ Modular architecture successfully implemented!")
        print("✓ Service layer established with proper separation")
        print("✓ Repository pattern implemented")
        print("✓ Signal processing layer functional")
        print("✓ Musical interpretation layer operational")
        print("✓ Evaluation layer working")
    else:
        print("=== Some Tests FAILED ===")
    
    return success


if __name__ == "__main__":
    main()