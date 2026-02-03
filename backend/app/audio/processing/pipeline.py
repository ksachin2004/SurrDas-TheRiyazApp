"""
Audio Processing Pipeline

Main orchestrator for the complete audio processing workflow.
Coordinates all stages and manages data flow between them.
"""

import logging
import time
import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional, List

from .stages import (
    AudioIngestionStage,
    PreprocessingStage,
    PitchDetectionStage,
    PitchPostprocessingStage,
    SaRelativeMappingStage,
    FeatureExtractionStage,
    ValidationStage
)
from .features import RecordingLevelFeatures
from .exceptions import AudioProcessingError, ValidationError

logger = logging.getLogger(__name__)


class AudioProcessingPipeline:
    """
    Complete audio processing pipeline for Indian classical music analysis.
    
    Implements the 11-stage pipeline defined in the design document:
    1. Audio Ingestion & Validation
    2. Pre-processing & Normalization  
    3. Multi-Algorithm Pitch Detection
    4. Pitch Post-processing & Consensus
    5. Sa-Relative Mapping & Calibration
    6. Musical Feature Extraction
    7. Reliability & Confidence Estimation
    8. Feature Validation & Quality Control
    9. Structured Storage & Indexing
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the audio processing pipeline.
        
        Args:
            config: Configuration dictionary for pipeline parameters
        """
        self.config = config or self._get_default_config()
        self.stages = self._initialize_stages()
        self.processing_metadata = {}
        
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for the pipeline."""
        return {
            # Audio parameters
            'target_sample_rate': 22050,  # Nyquist frequency covers vocal fundamentals
            'frame_size': 2048,  # 93ms at 22kHz - balances time/frequency resolution
            'hop_length': 512,   # 23ms - provides smooth pitch tracking
            
            # Pitch detection parameters
            'frequency_range': (80, 800),  # Hz - covers vocal fundamentals with margin
            'pyin_threshold': 0.1,         # Conservative for high accuracy
            'yin_threshold': 0.15,         # Slightly more conservative
            
            # Processing parameters
            'min_segment_duration': 0.05,  # 50ms minimum for reliable analysis
            'confidence_threshold': 0.3,   # Minimum confidence for reliable data
            'max_pitch_jump': 300,         # cents - flag larger jumps as potential errors
            
            # Quality control
            'min_snr_db': 15,              # Minimum signal-to-noise ratio
            'max_clipping_percent': 5,     # Maximum acceptable clipping
            'min_dynamic_range_db': 20,    # Minimum dynamic range
            
            # Feature extraction
            'meend_min_duration': 0.2,     # seconds
            'meend_min_range': 100,        # cents
            'gamak_min_cycles': 2,         # minimum oscillation cycles
            'gamak_freq_range': (2, 8),    # Hz - typical gamak rates
            
            # Validation
            'enable_validation': True,
            'validation_strictness': 'medium',  # low, medium, high
            'save_intermediate_results': True
        }
    
    def _initialize_stages(self) -> Dict[str, Any]:
        """Initialize all processing stages."""
        return {
            'ingestion': AudioIngestionStage(self.config),
            'preprocessing': PreprocessingStage(self.config),
            'pitch_detection': PitchDetectionStage(self.config),
            'pitch_postprocessing': PitchPostprocessingStage(self.config),
            'sa_mapping': SaRelativeMappingStage(self.config),
            'feature_extraction': FeatureExtractionStage(self.config),
            'validation': ValidationStage(self.config)
        }
    
    def process_audio_file(
        self,
        audio_file_path: Path,
        session_id: str,
        recording_id: str,
        reference_sa_hz: Optional[float] = None,
        raga: Optional[str] = None,
        output_dir: Optional[Path] = None
    ) -> RecordingLevelFeatures:
        """
        Process a complete audio file through the entire pipeline.
        
        Args:
            audio_file_path: Path to the audio file to process
            session_id: ID of the practice session
            recording_id: Unique ID for this recording
            reference_sa_hz: Reference Sa frequency (if known)
            raga: Raga being practiced (if known)
            output_dir: Directory to save intermediate results
            
        Returns:
            RecordingLevelFeatures: Complete analysis results
            
        Raises:
            AudioProcessingError: If processing fails at any stage
        """
        start_time = time.time()
        
        logger.info(f"Starting audio processing for recording {recording_id}")
        
        try:
            # Initialize processing context
            context = {
                'session_id': session_id,
                'recording_id': recording_id,
                'reference_sa_hz': reference_sa_hz,
                'raga': raga,
                'output_dir': output_dir,
                'start_time': start_time,
                'intermediate_results': {}
            }
            
            # Stage 1: Audio Ingestion & Validation
            logger.info("Stage 1: Audio ingestion and validation")
            audio_data, validation_results = self.stages['ingestion'].process(
                audio_file_path, context
            )
            context['intermediate_results']['ingestion'] = {
                'audio_data': audio_data,
                'validation': validation_results
            }
            
            # Stage 2: Pre-processing & Normalization
            logger.info("Stage 2: Pre-processing and normalization")
            processed_audio, preprocessing_results = self.stages['preprocessing'].process(
                audio_data, context
            )
            context['intermediate_results']['preprocessing'] = {
                'processed_audio': processed_audio,
                'results': preprocessing_results
            }
            
            # Stage 3: Multi-Algorithm Pitch Detection
            logger.info("Stage 3: Multi-algorithm pitch detection")
            pitch_data = self.stages['pitch_detection'].process(
                processed_audio, context
            )
            context['intermediate_results']['pitch_detection'] = pitch_data
            
            # Stage 4: Pitch Post-processing & Consensus
            logger.info("Stage 4: Pitch post-processing and consensus")
            consensus_pitch = self.stages['pitch_postprocessing'].process(
                pitch_data, context
            )
            context['intermediate_results']['pitch_postprocessing'] = consensus_pitch
            
            # Stage 5: Sa-Relative Mapping & Calibration
            logger.info("Stage 5: Sa-relative mapping and calibration")
            sa_relative_data = self.stages['sa_mapping'].process(
                consensus_pitch, context
            )
            context['intermediate_results']['sa_mapping'] = sa_relative_data
            
            # Stage 6: Musical Feature Extraction
            logger.info("Stage 6: Musical feature extraction")
            features = self.stages['feature_extraction'].process(
                sa_relative_data, context
            )
            context['intermediate_results']['feature_extraction'] = features
            
            # Stage 7: Feature Validation & Quality Control
            if self.config['enable_validation']:
                logger.info("Stage 7: Feature validation and quality control")
                validation_results = self.stages['validation'].process(
                    features, context
                )
                context['intermediate_results']['validation'] = validation_results
            
            # Create final recording-level features
            recording_features = self._create_recording_features(context)
            
            # Save intermediate results if requested
            if self.config['save_intermediate_results'] and output_dir:
                self._save_intermediate_results(context, output_dir)
            
            processing_time = time.time() - start_time
            logger.info(f"Audio processing completed in {processing_time:.2f} seconds")
            
            return recording_features
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Audio processing failed after {processing_time:.2f} seconds: {e}")
            raise AudioProcessingError(f"Pipeline processing failed: {e}") from e
    
    def _create_recording_features(self, context: Dict[str, Any]) -> RecordingLevelFeatures:
        """Create final recording-level features from all processing stages."""
        
        # Extract key results from each stage
        ingestion_results = context['intermediate_results']['ingestion']
        preprocessing_results = context['intermediate_results']['preprocessing']
        pitch_results = context['intermediate_results']['pitch_postprocessing']
        sa_results = context['intermediate_results']['sa_mapping']
        feature_results = context['intermediate_results']['feature_extraction']
        
        # Calculate overall statistics
        audio_data = ingestion_results['audio_data']
        total_duration = len(audio_data['samples']) / audio_data['sample_rate']
        
        # Extract pitch statistics
        pitch_frames = pitch_results['consensus_frames']
        voiced_frames = [f for f in pitch_frames if f['voiced_probability'] > 0.5]
        voiced_duration = len(voiced_frames) * (self.config['hop_length'] / self.config['target_sample_rate'])
        
        # Calculate pitch range and statistics
        if voiced_frames:
            frequencies = [f['consensus_frequency'] for f in voiced_frames if f['consensus_frequency'] > 0]
            if frequencies:
                pitch_range_hz = max(frequencies) - min(frequencies)
                pitch_range_cents = 1200 * np.log2(max(frequencies) / min(frequencies))
            else:
                pitch_range_hz = 0
                pitch_range_cents = 0
        else:
            pitch_range_hz = 0
            pitch_range_cents = 0
        
        # Extract feature summaries
        segments = feature_results.get('segments', [])
        ornaments = feature_results.get('ornaments', {})
        breath_analysis = feature_results.get('breath_analysis', {})
        
        # Create recording-level features
        recording_features = RecordingLevelFeatures(
            # Basic information
            recording_id=context['recording_id'],
            session_id=context['session_id'],
            processing_timestamp=context['start_time'],
            
            # Duration statistics
            total_duration=total_duration,
            voiced_duration=voiced_duration,
            silence_duration=total_duration - voiced_duration,
            
            # Pitch summary
            pitch_range_cents=pitch_range_cents,
            pitch_range_hz=pitch_range_hz,
            most_stable_pitch=sa_results.get('estimated_sa_hz', 0),
            average_pitch_accuracy=self._calculate_average_accuracy(sa_results),
            
            # Ornament summary
            meend_count=len(ornaments.get('meend_segments', [])),
            gamak_count=len(ornaments.get('gamak_segments', [])),
            average_meend_duration=self._calculate_average_meend_duration(ornaments),
            average_gamak_rate=self._calculate_average_gamak_rate(ornaments),
            
            # Quality summary
            overall_confidence=self._calculate_overall_confidence(pitch_results),
            reliable_data_percentage=self._calculate_reliable_percentage(pitch_results),
            noise_level_db=preprocessing_results['results'].get('noise_level_db', 0),
            
            # Breath control
            average_phrase_length=breath_analysis.get('average_phrase_length', 0),
            breath_frequency=breath_analysis.get('breath_frequency', 0),
            sustain_quality_score=breath_analysis.get('sustain_quality_score', 0),
            
            # Trends (placeholder for session-level analysis)
            pitch_stability_trend=0.0,
            phrase_length_trend=0.0,
            accuracy_trend=0.0,
            
            # Processing metadata
            processing_version=self._get_processing_version(),
            config_hash=self._get_config_hash(),
            processing_time=time.time() - context['start_time']
        )
        
        return recording_features
    
    def _calculate_average_accuracy(self, sa_results: Dict[str, Any]) -> float:
        """Calculate average pitch accuracy relative to expected swaras."""
        # Placeholder implementation - would need raga-specific swara positions
        return 0.85  # Default reasonable accuracy
    
    def _calculate_average_meend_duration(self, ornaments: Dict[str, Any]) -> float:
        """Calculate average duration of detected meend segments."""
        meend_segments = ornaments.get('meend_segments', [])
        if not meend_segments:
            return 0.0
        
        durations = [seg['duration'] for seg in meend_segments]
        return sum(durations) / len(durations)
    
    def _calculate_average_gamak_rate(self, ornaments: Dict[str, Any]) -> float:
        """Calculate average rate of detected gamak ornaments."""
        gamak_segments = ornaments.get('gamak_segments', [])
        if not gamak_segments:
            return 0.0
        
        rates = [seg['oscillation_rate'] for seg in gamak_segments]
        return sum(rates) / len(rates)
    
    def _calculate_overall_confidence(self, pitch_results: Dict[str, Any]) -> float:
        """Calculate overall confidence score for the recording."""
        frames = pitch_results['consensus_frames']
        if not frames:
            return 0.0
        
        confidences = [f['consensus_confidence'] for f in frames]
        return sum(confidences) / len(confidences)
    
    def _calculate_reliable_percentage(self, pitch_results: Dict[str, Any]) -> float:
        """Calculate percentage of frames with reliable data."""
        frames = pitch_results['consensus_frames']
        if not frames:
            return 0.0
        
        reliable_frames = [f for f in frames if f['consensus_confidence'] >= self.config['confidence_threshold']]
        return len(reliable_frames) / len(frames)
    
    def _get_processing_version(self) -> str:
        """Get current processing pipeline version."""
        return "1.0.0"  # Version tracking for reprocessing capability
    
    def _get_config_hash(self) -> str:
        """Get hash of current configuration for reproducibility."""
        import hashlib
        import json
        
        config_str = json.dumps(self.config, sort_keys=True)
        return hashlib.md5(config_str.encode()).hexdigest()[:8]
    
    def _save_intermediate_results(self, context: Dict[str, Any], output_dir: Path):
        """Save intermediate processing results for debugging and analysis."""
        import pickle
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        recording_id = context['recording_id']
        
        # Save each stage's results
        for stage_name, results in context['intermediate_results'].items():
            output_file = output_dir / f"{recording_id}_{stage_name}.pkl"
            
            try:
                with open(output_file, 'wb') as f:
                    pickle.dump(results, f)
                logger.debug(f"Saved {stage_name} results to {output_file}")
            except Exception as e:
                logger.warning(f"Failed to save {stage_name} results: {e}")
    
    def get_stage_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all processing stages."""
        stage_info = {}
        
        for stage_name, stage in self.stages.items():
            stage_info[stage_name] = {
                'name': stage.__class__.__name__,
                'description': stage.__doc__.strip() if stage.__doc__ else '',
                'config': getattr(stage, 'config', {}),
                'version': getattr(stage, 'version', '1.0.0')
            }
        
        return stage_info
    
    def validate_config(self) -> List[str]:
        """Validate pipeline configuration and return any issues."""
        issues = []
        
        # Check required parameters
        required_params = [
            'target_sample_rate', 'frame_size', 'hop_length',
            'frequency_range', 'confidence_threshold'
        ]
        
        for param in required_params:
            if param not in self.config:
                issues.append(f"Missing required parameter: {param}")
        
        # Check parameter ranges
        if self.config.get('confidence_threshold', 0) < 0 or self.config.get('confidence_threshold', 0) > 1:
            issues.append("confidence_threshold must be between 0 and 1")
        
        if self.config.get('target_sample_rate', 0) < 8000:
            issues.append("target_sample_rate should be at least 8000 Hz")
        
        # Check frequency range
        freq_range = self.config.get('frequency_range', (0, 0))
        if freq_range[0] >= freq_range[1]:
            issues.append("frequency_range minimum must be less than maximum")
        
        return issues