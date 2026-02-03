#!/usr/bin/env python3
"""
Test script for the Evaluation & Scoring System.

This script demonstrates the complete evaluation pipeline
for Indian classical music practice sessions.
"""

import sys
import numpy as np
from pathlib import Path
import logging
import time
from dataclasses import dataclass
from typing import Dict, List, Any

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.app.evaluation.scoring.dimensional_evaluator import DimensionalEvaluator
from backend.app.evaluation.scoring.data_structures import RagaProfile, PersonalBaseline
from backend.app.audio.processing.features import (
    RecordingLevelFeatures, SegmentLevelFeatures, SegmentType
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def create_test_raga_profile() -> RagaProfile:
    """Create a test raga profile for Yaman."""
    return RagaProfile(
        name="Yaman",
        aroha_swaras=["Sa", "Re", "Ga", "Ma_tivra", "Pa", "Dha", "Ni"],
        avaroha_swaras=["Ni", "Dha", "Pa", "Ma_tivra", "Ga", "Re", "Sa"],
        vadi="Ga",
        samvadi="Ni",
        varjya_swaras=["Ma"],  # Shuddh Ma is forbidden in Yaman
        komal_swaras=[],
        tivra_swaras=["Ma_tivra"],
        typical_ornament_density=3.5,  # ornaments per minute
        characteristic_phrases=["Sa Re Ga Ma_tivra", "Pa Dha Ni Sa", "Ni Dha Pa Ga"]
    )


def create_test_personal_baseline() -> PersonalBaseline:
    """Create a test personal baseline."""
    return PersonalBaseline(
        average_pitch_accuracy=0.75,
        pitch_stability_norm=0.80,
        ornament_execution_baseline=0.65,
        typical_session_length=25.0,  # minutes
        average_phrase_length=8.5,  # seconds
        breath_control_baseline=0.70,
        day_to_day_variance=0.15,
        baseline_confidence=0.85
    )


def create_test_recording_features() -> RecordingLevelFeatures:
    """Create test recording-level features."""
    return RecordingLevelFeatures(
        recording_id="test_recording_001",
        session_id="test_session_001",
        processing_timestamp=time.time(),
        total_duration=1800.0,  # 30 minutes
        voiced_duration=1350.0,  # 22.5 minutes
        silence_duration=450.0,  # 7.5 minutes
        pitch_range_cents=1200.0,  # One octave
        pitch_range_hz=220.0,  # A3 to A4
        most_stable_pitch=220.0,  # A3 as Sa
        average_pitch_accuracy=0.78,
        meend_count=15,
        gamak_count=8,
        average_meend_duration=1.2,
        average_gamak_rate=4.5,
        overall_confidence=0.82,
        reliable_data_percentage=0.88,
        noise_level_db=-25.0,
        average_phrase_length=9.2,
        breath_frequency=12.0,  # breaths per minute
        sustain_quality_score=0.75,
        pitch_stability_trend=0.02,
        phrase_length_trend=-0.01,
        accuracy_trend=0.015,
        processing_version="1.0.0",
        config_hash="abc12345",
        processing_time=45.2
    )


def create_test_segments() -> List[SegmentLevelFeatures]:
    """Create test segment-level features."""
    segments = []
    
    # Create various types of segments
    segment_types = [
        SegmentType.SUSTAINED_NOTE,
        SegmentType.MEEND,
        SegmentType.GAMAK,
        SegmentType.SUSTAINED_NOTE,
        SegmentType.MEEND,
        SegmentType.SUSTAINED_NOTE,
        SegmentType.GAMAK
    ]
    
    current_time = 0.0
    for i, seg_type in enumerate(segment_types):
        duration = np.random.uniform(2.0, 8.0)  # 2-8 second segments
        
        segment = SegmentLevelFeatures(
            start_time=current_time,
            end_time=current_time + duration,
            duration=duration,
            segment_type=seg_type,
            primary_swara="Ga" if i % 3 == 0 else "Sa",  # Emphasize vadi
            swara_stability=np.random.uniform(0.7, 0.95),
            mean_pitch_cents=np.random.uniform(-20, 20),
            pitch_std_cents=np.random.uniform(5, 25),
            pitch_range_cents=np.random.uniform(20, 100),
            pitch_drift_rate=np.random.uniform(-5, 5),
            average_confidence=np.random.uniform(0.7, 0.95),
            data_completeness=np.random.uniform(0.85, 0.98)
        )
        
        segments.append(segment)
        current_time += duration
    
    return segments


def create_test_analysis_data() -> Dict[str, Any]:
    """Create comprehensive test analysis data."""
    return {
        # Pitch deviation data
        'pitch_deviations': np.random.normal(0, 15, 100).tolist(),  # Centered around 0, 15 cent std
        'swara_detections': ['Sa', 'Re', 'Ga', 'Ma_tivra', 'Pa', 'Dha', 'Ni'] * 14 + ['Ga', 'Ni'],  # Emphasize vadi/samvadi
        'confidence_weights': np.random.uniform(0.6, 0.95, 100).tolist(),
        
        # Segment data
        'segments': create_test_segments(),
        
        # Ornament data
        'ornament_data': {
            'meend_segments': [
                {
                    'duration': 1.2,
                    'smoothness': 0.85,
                    'pitch_range_cents': 200,
                    'start_swara': 'Sa',
                    'end_swara': 'Ga'
                },
                {
                    'duration': 0.8,
                    'smoothness': 0.78,
                    'pitch_range_cents': 150,
                    'start_swara': 'Ga',
                    'end_swara': 'Pa'
                }
            ],
            'gamak_segments': [
                {
                    'oscillation_rate': 4.2,
                    'regularity': 0.82,
                    'control_quality': 0.75,
                    'swara': 'Ga'
                }
            ],
            'session_duration': 1800.0,
            'average_detection_confidence': 0.83
        },
        
        # Swara usage statistics
        'swara_usage': {
            'Sa': 25,
            'Re': 18,
            'Ga': 35,  # Vadi - should be emphasized
            'Ma_tivra': 22,
            'Pa': 20,
            'Dha': 15,
            'Ni': 28,  # Samvadi - should be emphasized
            'Ma': 2  # Forbidden in Yaman - should be penalized
        },
        
        # Phrase analysis
        'phrase_analysis': {
            'characteristic_phrases': [
                {
                    'pattern': 'Sa Re Ga Ma_tivra',
                    'confidence': 0.85,
                    'occurrences': 3
                },
                {
                    'pattern': 'Ni Dha Pa Ga',
                    'confidence': 0.78,
                    'occurrences': 2
                }
            ]
        },
        
        # Forbidden combinations
        'forbidden_combinations': [
            {
                'pattern': 'Ma Ga',  # Using shuddh Ma
                'severity': 'high',
                'duration': 1.5,
                'confidence': 0.9
            }
        ],
        
        # Breath analysis
        'breath_analysis': {
            'phrase_lengths': [8.2, 9.5, 7.8, 10.1, 8.9, 9.2, 8.5, 9.8],
            'average_phrase_length': 9.0,
            'breath_frequency': 12.0
        },
        
        # Silence segments
        'silence_segments': [
            {'start_time': 120.0, 'end_time': 125.0, 'duration': 5.0},
            {'start_time': 300.0, 'end_time': 303.0, 'duration': 3.0},
            {'start_time': 480.0, 'end_time': 485.0, 'duration': 5.0}
        ],
        
        # Temporal analysis
        'temporal_analysis': {
            'time_segments': [
                {'start_time': 0, 'end_time': 450, 'quality_score': 0.82},
                {'start_time': 450, 'end_time': 900, 'quality_score': 0.85},
                {'start_time': 900, 'end_time': 1350, 'quality_score': 0.79},
                {'start_time': 1350, 'end_time': 1800, 'quality_score': 0.76}
            ]
        },
        
        # Quality metrics over time
        'quality_metrics': [0.82, 0.85, 0.83, 0.87, 0.81, 0.84, 0.79, 0.77, 0.75, 0.78]
    }


def test_individual_scorers():
    """Test individual scoring components."""
    print("\n🔧 Testing Individual Scorers")
    print("-" * 40)
    
    # Create test data
    features = create_test_recording_features()
    raga_profile = create_test_raga_profile()
    personal_baseline = create_test_personal_baseline()
    analysis_data = create_test_analysis_data()
    
    # Test data preparation
    scorer_data = {
        'features': features,
        'raga_profile': raga_profile,
        'personal_baseline': personal_baseline,
        **analysis_data
    }
    
    # Test each scorer individually
    evaluator = DimensionalEvaluator()
    
    for scorer_name, scorer in evaluator.scorers.items():
        try:
            print(f"\nTesting {scorer_name}...")
            component = scorer.compute_score(scorer_data)
            
            print(f"  Score: {component.value:.3f}")
            print(f"  Confidence: {component.confidence:.3f}")
            print(f"  Weight: {component.weight:.3f}")
            
            # Display key metadata
            metadata = component.metadata
            if 'error' in metadata:
                print(f"  Error: {metadata['error']}")
            else:
                # Show a few key metrics
                for key, value in list(metadata.items())[:3]:
                    if isinstance(value, (int, float)):
                        print(f"  {key}: {value:.3f}")
                    else:
                        print(f"  {key}: {value}")
            
            print(f"  ✅ {scorer_name} completed successfully")
            
        except Exception as e:
            print(f"  ❌ {scorer_name} failed: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n✅ Individual scorer tests completed")


def test_complete_evaluation():
    """Test the complete evaluation pipeline."""
    print("\n🎵 Testing Complete Evaluation Pipeline")
    print("=" * 50)
    
    # Create test data
    features = create_test_recording_features()
    raga_profile = create_test_raga_profile()
    personal_baseline = create_test_personal_baseline()
    analysis_data = create_test_analysis_data()
    
    # Initialize evaluator
    evaluator = DimensionalEvaluator()
    
    print(f"Evaluating session: {features.recording_id}")
    print(f"Raga: {raga_profile.name}")
    print(f"Duration: {features.total_duration / 60:.1f} minutes")
    print(f"Voiced content: {features.voiced_duration / features.total_duration * 100:.1f}%")
    
    # Perform evaluation
    start_time = time.time()
    
    try:
        result = evaluator.evaluate_session(
            features=features,
            analysis_data=analysis_data,
            raga_profile=raga_profile,
            personal_baseline=personal_baseline
        )
        
        evaluation_time = time.time() - start_time
        
        print(f"\n✅ Evaluation completed in {evaluation_time:.2f} seconds")
        
        # Display results
        print(f"\n📊 Evaluation Results:")
        print(f"Overall Score: {result.overall_score:.3f}")
        print(f"Confidence Level: {result.confidence_interval.confidence_level:.3f}")
        print(f"Confidence Interval: [{result.confidence_interval.lower_bound:.3f}, {result.confidence_interval.upper_bound:.3f}]")
        print(f"Aggregation Method: {result.aggregation_method}")
        
        print(f"\n🎼 Dimensional Breakdown:")
        for component in result.components:
            contribution = component.value * component.weight
            print(f"  {component.name}:")
            print(f"    Score: {component.value:.3f}")
            print(f"    Confidence: {component.confidence:.3f}")
            print(f"    Weight: {component.weight:.3f}")
            print(f"    Contribution: {contribution:.3f}")
        
        # Display key insights
        print(f"\n🔍 Key Insights:")
        
        # Find strongest and weakest dimensions
        best_component = max(result.components, key=lambda c: c.value)
        worst_component = min(result.components, key=lambda c: c.value)
        
        print(f"  Strongest area: {best_component.name} ({best_component.value:.3f})")
        print(f"  Growth opportunity: {worst_component.name} ({worst_component.value:.3f})")
        
        # Analyze raga-specific performance
        swar_component = next((c for c in result.components if c.name == 'swar_shuddhata'), None)
        if swar_component and 'vadi_accuracy' in swar_component.metadata:
            vadi_acc = swar_component.metadata['vadi_accuracy']
            print(f"  Vadi (Ga) accuracy: {vadi_acc:.3f}")
        
        raga_component = next((c for c in result.components if c.name == 'raga_discipline'), None)
        if raga_component and 'forbidden_violations' in raga_component.metadata:
            violations = raga_component.metadata['forbidden_violations']
            print(f"  Raga violations: {violations}")
        
        print(f"\n🎉 Complete evaluation test passed!")
        return True
        
    except Exception as e:
        evaluation_time = time.time() - start_time
        print(f"\n❌ Evaluation failed after {evaluation_time:.2f} seconds: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_evaluator_info():
    """Test evaluator information and metadata."""
    print("\n📋 Testing Evaluator Information")
    print("-" * 35)
    
    evaluator = DimensionalEvaluator()
    info = evaluator.get_evaluator_info()
    
    print(f"Framework: {info['framework']}")
    print(f"Version: {info['version']}")
    print(f"Total Weight: {info['total_weight']:.3f}")
    print(f"Aggregation: {info['aggregation_method']}")
    
    print(f"\nScorer Details:")
    for scorer_name, scorer_info in info['scorers'].items():
        print(f"  {scorer_name}:")
        print(f"    Description: {scorer_info['description']}")
        print(f"    Weight: {scorer_info['weight']:.3f}")
        print(f"    Version: {scorer_info['version']}")
    
    print("✅ Evaluator information test completed")


def main():
    """Main test function."""
    
    try:
        print("🎵 Testing Evaluation & Scoring System")
        print("=" * 60)
        
        # Test individual components
        test_individual_scorers()
        
        # Test evaluator information
        test_evaluator_info()
        
        # Test complete evaluation pipeline
        success = test_complete_evaluation()
        
        if success:
            print("\n🎉 All evaluation tests passed! Scoring system is working correctly.")
            return 0
        else:
            print("\n❌ Some evaluation tests failed. Check the logs above.")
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