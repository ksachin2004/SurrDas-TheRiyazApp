#!/usr/bin/env python3
"""
Test script for the Audio Processing & Feature Extraction system.

This script demonstrates the complete audio processing pipeline
for Indian classical music analysis.
"""

import sys
import numpy as np
import soundfile as sf
from pathlib import Path
import logging
import time

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.app.audio.processing import AudioProcessingPipeline
from backend.app.audio.processing.exceptions import AudioProcessingError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def create_test_audio_file(output_path: Path, duration: float = 10.0, sample_rate: int = 22050):
    """
    Create a synthetic test audio file for demonstration.
    
    Simulates a vocal recording with:
    - Fundamental frequency sweep (simulating meend)
    - Some vibrato (simulating gamak)
    - Noise and silence periods
    """
    logger.info(f"Creating test audio file: {output_path}")
    
    # Time array
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    
    # Create a frequency sweep from 200 Hz to 400 Hz (simulating vocal range)
    base_freq = 200 + 200 * (t / duration)  # Linear sweep
    
    # Add vibrato (simulating gamak)
    vibrato_rate = 5  # Hz
    vibrato_depth = 10  # Hz
    vibrato = vibrato_depth * np.sin(2 * np.pi * vibrato_rate * t)
    
    # Combined frequency
    freq = base_freq + vibrato
    
    # Generate audio signal
    audio = 0.5 * np.sin(2 * np.pi * freq * t)
    
    # Add some harmonics for realism
    audio += 0.2 * np.sin(2 * np.pi * 2 * freq * t)  # Second harmonic
    audio += 0.1 * np.sin(2 * np.pi * 3 * freq * t)  # Third harmonic
    
    # Add some noise
    noise = 0.05 * np.random.randn(len(audio))
    audio += noise
    
    # Add silence periods (simulating breath breaks)
    silence_start = int(0.3 * len(audio))
    silence_end = int(0.35 * len(audio))
    audio[silence_start:silence_end] = 0
    
    silence_start = int(0.7 * len(audio))
    silence_end = int(0.75 * len(audio))
    audio[silence_start:silence_end] = 0
    
    # Normalize
    audio = audio / np.max(np.abs(audio)) * 0.9
    
    # Save as WAV file
    sf.write(str(output_path), audio, sample_rate)
    
    logger.info(f"Test audio file created: {duration}s, {sample_rate} Hz")


def test_audio_processing_pipeline():
    """Test the complete audio processing pipeline."""
    
    print("🎵 Testing Audio Processing & Feature Extraction System")
    print("=" * 60)
    
    # Create test audio file
    test_audio_path = Path("test_vocal_recording.wav")
    create_test_audio_file(test_audio_path, duration=15.0)
    
    try:
        # Initialize pipeline with custom configuration
        config = {
            # Audio parameters
            'target_sample_rate': 22050,
            'frame_size': 2048,
            'hop_length': 512,
            
            # Pitch detection parameters
            'frequency_range': (80, 800),
            'pyin_threshold': 0.1,
            'yin_threshold': 0.15,
            'confidence_threshold': 0.3,
            
            # Feature extraction parameters
            'meend_min_duration': 0.2,
            'meend_min_range': 100,
            'gamak_min_cycles': 2,
            'gamak_freq_range': (2, 8),
            
            # Quality control
            'min_snr_db': 10,  # Lower threshold for test
            'max_clipping_percent': 10,
            'min_dynamic_range_db': 15,
            
            # Processing options
            'enable_validation': True,
            'save_intermediate_results': True
        }
        
        # Create pipeline
        pipeline = AudioProcessingPipeline(config)
        
        # Validate configuration
        config_issues = pipeline.validate_config()
        if config_issues:
            print(f"⚠️  Configuration issues: {config_issues}")
        else:
            print("✅ Pipeline configuration validated")
        
        # Display pipeline information
        print("\n📋 Pipeline Stages:")
        stage_info = pipeline.get_stage_info()
        for stage_name, info in stage_info.items():
            print(f"  {stage_name}: {info['name']}")
        
        # Process the test audio file
        print(f"\n🔄 Processing audio file: {test_audio_path}")
        
        start_time = time.time()
        
        # Process with test parameters
        results = pipeline.process_audio_file(
            audio_file_path=test_audio_path,
            session_id="test_session_001",
            recording_id="test_recording_001",
            reference_sa_hz=220.0,  # A3 as reference Sa
            raga="Yaman",
            output_dir=Path("test_output")
        )
        
        processing_time = time.time() - start_time
        
        print(f"✅ Processing completed in {processing_time:.2f} seconds")
        
        # Display results summary
        print("\n📊 Processing Results Summary:")
        summary = results.get_summary_stats()
        
        print(f"  Duration: {summary['duration_minutes']:.1f} minutes")
        print(f"  Voiced content: {summary['voiced_percentage']:.1f}%")
        print(f"  Pitch range: {summary['pitch_range_semitones']:.1f} semitones")
        print(f"  Ornament density: {summary['ornament_density']:.1f} per minute")
        print(f"  Overall quality: {summary['overall_quality']:.2f}")
        print(f"  Breath control: {summary['breath_control_score']:.2f}")
        
        # Display detailed features
        print(f"\n🎼 Musical Features:")
        print(f"  Total duration: {results.total_duration:.1f}s")
        print(f"  Voiced duration: {results.voiced_duration:.1f}s")
        print(f"  Pitch range: {results.pitch_range_cents:.0f} cents")
        print(f"  Most stable pitch: {results.most_stable_pitch:.1f} Hz")
        print(f"  Meend segments: {results.meend_count}")
        print(f"  Gamak segments: {results.gamak_count}")
        print(f"  Average phrase length: {results.average_phrase_length:.1f}s")
        print(f"  Overall confidence: {results.overall_confidence:.2f}")
        print(f"  Reliable data: {results.reliable_data_percentage:.1%}")
        
        # Display processing metadata
        print(f"\n⚙️  Processing Metadata:")
        print(f"  Processing version: {results.processing_version}")
        print(f"  Config hash: {results.config_hash}")
        print(f"  Processing time: {results.processing_time:.2f}s")
        
        print(f"\n🎉 Audio processing test completed successfully!")
        
        # Test serialization
        print(f"\n💾 Testing serialization...")
        results_dict = results.to_dict(include_detailed=False)
        print(f"  Serialized {len(results_dict)} fields")
        
        detailed_dict = results.to_dict(include_detailed=True)
        print(f"  Detailed serialization: {len(detailed_dict)} fields")
        
        return True
        
    except AudioProcessingError as e:
        print(f"❌ Audio processing failed: {e}")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Clean up test file
        if test_audio_path.exists():
            test_audio_path.unlink()
            print(f"🧹 Cleaned up test file: {test_audio_path}")


def test_individual_components():
    """Test individual components of the audio processing system."""
    
    print("\n🔧 Testing Individual Components")
    print("-" * 40)
    
    # Test feature data structures
    print("Testing feature data structures...")
    
    from backend.app.audio.processing.features import (
        FrameLevelFeatures, SegmentLevelFeatures, RecordingLevelFeatures,
        SegmentType, OrnamentType
    )
    
    # Create test frame features
    frame_features = FrameLevelFeatures(
        timestamp=1.0,
        frame_duration=0.023,
        consensus_frequency=220.0,
        consensus_confidence=0.85,
        sa_relative_cents=0.0,
        pyin_frequency=220.5,
        pyin_confidence=0.9,
        yin_frequency=219.8,
        yin_confidence=0.8,
        autocorr_frequency=220.2,
        autocorr_confidence=0.7,
        voiced_probability=0.9,
        noise_level=-30.0,
        signal_quality=0.85,
        estimated_swara="Sa",
        swara_confidence=0.8,
        ornament_type=OrnamentType.NONE
    )
    
    print(f"✅ Frame features created: {frame_features.consensus_frequency} Hz")
    
    # Test serialization
    frame_dict = frame_features.to_dict()
    print(f"✅ Frame serialization: {len(frame_dict)} fields")
    
    # Create test segment features
    segment_features = SegmentLevelFeatures(
        start_time=1.0,
        end_time=3.0,
        duration=2.0,
        segment_type=SegmentType.SUSTAINED_NOTE,
        primary_swara="Sa",
        swara_stability=0.9,
        mean_pitch_cents=0.0,
        pitch_std_cents=5.0,
        pitch_range_cents=20.0,
        pitch_drift_rate=2.0,
        average_confidence=0.85,
        data_completeness=0.95
    )
    
    print(f"✅ Segment features created: {segment_features.segment_type.value}")
    
    # Create test recording features
    recording_features = RecordingLevelFeatures(
        recording_id="test_001",
        session_id="session_001",
        processing_timestamp=time.time(),
        total_duration=60.0,
        voiced_duration=45.0,
        silence_duration=15.0,
        pitch_range_cents=1200.0,
        pitch_range_hz=220.0,
        most_stable_pitch=220.0,
        average_pitch_accuracy=0.85,
        meend_count=5,
        gamak_count=3,
        average_meend_duration=1.5,
        average_gamak_rate=4.0,
        overall_confidence=0.8,
        reliable_data_percentage=0.9,
        noise_level_db=-25.0,
        average_phrase_length=8.0,
        breath_frequency=12.0,
        sustain_quality_score=0.85,
        pitch_stability_trend=0.02,
        phrase_length_trend=-0.01,
        accuracy_trend=0.01,
        processing_version="1.0.0",
        config_hash="abc12345",
        processing_time=15.5
    )
    
    print(f"✅ Recording features created: {recording_features.total_duration}s")
    
    # Test summary statistics
    summary = recording_features.get_summary_stats()
    print(f"✅ Summary stats: {len(summary)} metrics")
    
    print("✅ All component tests passed!")


def main():
    """Main test function."""
    
    try:
        # Test individual components first
        test_individual_components()
        
        # Test complete pipeline
        success = test_audio_processing_pipeline()
        
        if success:
            print("\n🎉 All tests passed! Audio processing system is working correctly.")
            return 0
        else:
            print("\n❌ Some tests failed. Check the logs above.")
            return 1
            
    except KeyboardInterrupt:
        print("\n⏹️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test suite failed with unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())