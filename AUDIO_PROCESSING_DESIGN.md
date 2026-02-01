# Riyaz Tracker: Audio Processing & Feature Extraction Design

## Executive Summary

This document defines the audio intelligence layer for Riyaz Tracker, a system that converts raw vocal recordings into musically meaningful features for Indian classical music analysis. The design prioritizes accuracy and explainability over speed, treating audio as immutable ground truth while respecting the continuous pitch nature, micro-intonation, and ornamental complexity of Indian classical singing.

## 1. Design Principles & Philosophy

### 1.1 Core Principles

**Immutable Ground Truth**: Audio recordings are never modified, only analyzed. All processing creates derivative data that can be recomputed without affecting source material.

**Accuracy Over Speed**: Analysis correctness takes precedence over real-time performance. Complex algorithms are preferred when they yield more accurate musical insights.

**Algorithmic Transparency**: All processing steps use explainable algorithms. Black-box machine learning is avoided in favor of signal processing techniques that can be understood and validated by musicians.

**Non-Western Musical Assumptions**: The system avoids equal-tempered Western assumptions, instead embracing:
- Continuous pitch representation
- Microtonal accuracy (shruti-level precision)
- Context-dependent intonation
- Ornamental complexity as musical information, not noise

**Recomputation-Friendly**: All algorithms are versioned and parameterized to enable reprocessing as techniques improve, without losing historical context.

### 1.2 Musical Authenticity Requirements

**Shruti Sensitivity**: Analysis must detect pitch variations as small as 10-20 cents, the threshold for perceptible shruti differences in Indian classical music.

**Ornament Preservation**: Meend, gamak, and other ornaments are treated as primary musical content, not artifacts to be smoothed away.

**Contextual Interpretation**: The same frequency may represent different swaras depending on raga context, requiring Sa-relative analysis rather than absolute pitch classification.

## 2. End-to-End Processing Pipeline

### 2.1 Pipeline Architecture

```
Raw Audio File
    ↓
[1] Audio Ingestion & Validation
    ↓
[2] Pre-processing & Normalization
    ↓
[3] Multi-Algorithm Pitch Detection
    ↓
[4] Pitch Post-processing & Consensus
    ↓
[5] Sa-Relative Mapping & Calibration
    ↓
[6] Musical Feature Extraction
    ↓
[7] Reliability & Confidence Estimation
    ↓
[8] Feature Validation & Quality Control
    ↓
[9] Structured Storage & Indexing
```

### 2.2 Stage Boundaries & Data Flow

Each stage produces versioned, immutable outputs that serve as inputs to subsequent stages. This enables:
- Selective reprocessing when algorithms improve
- Parallel processing of different algorithm variants
- Detailed failure analysis and debugging
- Incremental feature addition without full recomputation

## 3. Stage 1: Audio Ingestion & Validation

### 3.1 Input Handling

**Supported Formats**: WAV, FLAC, M4A (lossless preferred)
**Sample Rate Strategy**: 
- Accept 44.1kHz, 48kHz, 96kHz inputs
- Resample to 22.05kHz for analysis (Nyquist frequency of 11kHz covers vocal fundamentals up to ~1kHz with harmonics)
- Preserve original files unchanged

**Channel Processing**:
- Convert stereo to mono using RMS combination: `mono = sqrt((left² + right²) / 2)`
- Preserve channel information for potential future stereo analysis

### 3.2 Initial Validation

```python
AudioValidation {
    file_integrity: BOOLEAN (checksum verification)
    format_supported: BOOLEAN
    duration_reasonable: BOOLEAN (30 seconds to 2 hours)
    sample_rate_adequate: BOOLEAN (≥22kHz)
    bit_depth_sufficient: BOOLEAN (≥16-bit)
    clipping_detected: FLOAT (percentage of clipped samples)
    dynamic_range: FLOAT (dB, peak to noise floor)
    estimated_vocal_content: FLOAT (0-1, energy in vocal frequency bands)
}
```

**Failure Modes**:
- Corrupted files → Reject with detailed error report
- Excessive clipping (>5%) → Flag for user attention but continue processing
- Insufficient dynamic range (<20dB) → Process with reduced confidence weighting

## 4. Stage 2: Pre-processing & Normalization

### 4.1 Amplitude Normalization

**Peak Normalization**: Scale to 90% of maximum range to prevent clipping during processing while preserving dynamic relationships.

**RMS Normalization**: Optional secondary normalization to -20dB RMS for consistent analysis levels across recordings with different singing volumes.

### 4.2 DC Offset Removal

Apply high-pass filter at 20Hz to remove DC bias without affecting vocal fundamentals (typically >80Hz).

### 4.3 Silence Detection & Segmentation

**Adaptive Threshold**: 
- Compute noise floor from initial 2-second segment
- Set silence threshold at noise floor + 6dB
- Use 50ms minimum silence duration to avoid breath-induced false positives

**Segment Classification**:
```python
SegmentType {
    SILENCE: Energy below threshold for >50ms
    VOCAL: Sustained energy with pitch content
    BREATH: Brief energy burst without clear pitch
    NOISE: Energy without vocal characteristics
    UNCERTAIN: Ambiguous content requiring manual review
}
```

### 4.4 Background Noise Profiling

**Noise Characterization**:
- Extract noise profile from silence segments
- Identify tanpura drone frequencies (if present)
- Detect environmental noise (fan, AC, room tone)

**Preservation Strategy**: 
- Profile noise but do NOT apply aggressive noise reduction
- Gentle spectral subtraction limited to -6dB maximum to preserve pitch integrity
- Flag recordings with excessive noise (SNR <15dB) rather than over-process

**Rationale**: Aggressive noise reduction can introduce pitch artifacts that compromise shruti accuracy. Better to analyze noisy but authentic pitch than clean but distorted pitch.

## 5. Stage 3: Multi-Algorithm Pitch Detection

### 5.1 Primary Algorithm: pYIN (Probabilistic YIN)

**Configuration**:
- Frame size: 2048 samples (93ms at 22kHz) - balances time/frequency resolution
- Hop length: 512 samples (23ms) - provides smooth pitch tracking
- Frequency range: 80-800Hz (covers vocal fundamentals with margin)
- Threshold: 0.1 (conservative for high accuracy)

**Advantages for Indian Classical Music**:
- Probabilistic output provides confidence estimates
- Robust to vibrato and ornaments
- Good performance on continuous pitch changes (meend)

### 5.2 Secondary Algorithm: YIN

**Configuration**:
- Same frame parameters as pYIN
- Threshold: 0.15 (slightly more conservative)
- Used for cross-validation and consensus building

### 5.3 Tertiary Algorithm: Autocorrelation-based

**Custom Implementation**:
- Normalized autocorrelation with parabolic interpolation
- Multiple candidate detection for octave error identification
- Particularly useful for low-confidence regions from primary algorithms

### 5.4 Frame-Level Processing

```python
PitchFrame {
    timestamp: FLOAT (seconds from recording start)
    
    # Primary algorithm results
    pyin_frequency: FLOAT (Hz, 0 if unvoiced)
    pyin_confidence: FLOAT (0-1)
    
    # Secondary algorithm results  
    yin_frequency: FLOAT (Hz, 0 if unvoiced)
    yin_confidence: FLOAT (0-1)
    
    # Tertiary algorithm results
    autocorr_frequency: FLOAT (Hz, 0 if unvoiced)
    autocorr_confidence: FLOAT (0-1)
    
    # Consensus and validation
    algorithm_agreement: FLOAT (0-1, how well algorithms agree)
    octave_error_detected: BOOLEAN
    voiced_probability: FLOAT (0-1, likelihood of vocal content)
}
```

### 5.5 Octave Error Detection

**Multi-Octave Validation**:
- Check if any algorithm reports frequency at 2x or 0.5x of others
- Use spectral analysis to identify true fundamental vs harmonics
- Apply musical context (previous pitch, expected range) for disambiguation

**Correction Strategy**:
- When octave error detected, use spectral centroid and harmonic analysis
- Prefer frequency that maintains musical continuity
- Flag corrected frames for reduced confidence weighting

## 6. Stage 4: Pitch Post-processing & Consensus

### 6.1 Consensus Algorithm

**Weighted Voting**:
```python
def compute_consensus_pitch(frame):
    algorithms = [
        (frame.pyin_frequency, frame.pyin_confidence, 0.5),  # 50% weight
        (frame.yin_frequency, frame.yin_confidence, 0.3),    # 30% weight  
        (frame.autocorr_frequency, frame.autocorr_confidence, 0.2)  # 20% weight
    ]
    
    # Only include voiced estimates
    voiced_algorithms = [(f, c, w) for f, c, w in algorithms if f > 0]
    
    if not voiced_algorithms:
        return 0, 0  # Unvoiced frame
    
    # Weighted average with confidence scaling
    total_weight = sum(c * w for f, c, w in voiced_algorithms)
    consensus_freq = sum(f * c * w for f, c, w in voiced_algorithms) / total_weight
    consensus_conf = total_weight / sum(w for f, c, w in voiced_algorithms)
    
    return consensus_freq, consensus_conf
```

### 6.2 Temporal Smoothing

**Median Filter**: Apply 5-frame median filter to remove isolated pitch errors while preserving rapid ornaments.

**Continuity Constraints**: 
- Flag jumps >200 cents between adjacent frames as potential errors
- Use linear interpolation across brief gaps (<100ms) when confidence is low
- Preserve intentional large jumps (octave leaps, phrase boundaries)

### 6.3 Unvoiced Frame Handling

**Classification Criteria**:
- All algorithms report unvoiced, OR
- Consensus confidence <0.3, OR
- Energy below vocal threshold

**Interpolation Strategy**:
- Gaps <50ms: Linear interpolation if flanked by confident voiced frames
- Gaps 50-200ms: Mark as breath/pause, no interpolation
- Gaps >200ms: Segment boundary, reset pitch tracking context

## 7. Stage 5: Sa-Relative Mapping & Calibration

### 7.1 Reference Sa Determination

**Manual Sa Input** (Preferred):
- User provides reference Sa frequency before or after recording
- Validate against detected pitch range (should be within vocal range)
- Store as session metadata for all recordings

**Automatic Sa Estimation** (Fallback):
```python
def estimate_sa_frequency(pitch_contour, confidence_weights):
    # Find most stable, frequently occurring pitch
    stable_pitches = extract_stable_regions(pitch_contour, min_duration=1.0)
    
    # Weight by duration and confidence
    weighted_histogram = compute_weighted_histogram(stable_pitches, confidence_weights)
    
    # Look for peaks that could represent Sa, Pa (perfect fifth), or other stable swaras
    candidates = find_histogram_peaks(weighted_histogram)
    
    # Use musical knowledge: Sa is often the most stable, lowest prominent pitch
    estimated_sa = select_most_likely_sa(candidates)
    
    return estimated_sa, confidence_score
```

### 7.2 Cents Conversion

**Formula**: `cents = 1200 * log2(frequency / sa_frequency)`

**Continuous Representation**: Store as floating-point cents, not quantized to semitones or swaras. This preserves microtonal information essential for shruti analysis.

### 7.3 Reference Drift Handling

**Drift Detection**:
- Monitor Sa-relative pitch distribution over time
- Detect systematic shifts that might indicate Sa reference drift
- Flag sessions with >20 cent systematic drift for review

**Compensation Strategy**:
- For long sessions (>30 minutes), allow gradual Sa adjustment
- Use stable pitch regions to track reference drift
- Maintain original and drift-corrected versions for comparison

## 8. Stage 6: Musical Feature Extraction

### 8.1 Pitch Deviation & Stability Metrics

**Instantaneous Deviation**:
```python
def compute_pitch_deviation(cents_contour, target_swara_cents):
    """Compute deviation from expected swara positions"""
    deviations = []
    for cent_value in cents_contour:
        # Find nearest swara in current raga
        nearest_swara = find_nearest_swara(cent_value, raga_swaras)
        deviation = cent_value - nearest_swara
        deviations.append(deviation)
    return deviations
```

**Sustained Note Stability**:
- Identify sustained regions (>500ms with <50 cent variation)
- Compute standard deviation of pitch within sustained regions
- Measure vibrato characteristics (frequency, amplitude, regularity)

**Micro-fluctuation Patterns**:
- High-frequency pitch variations (>5Hz modulation)
- Distinguish controlled vibrato from uncontrolled tremolo
- Quantify breath-induced pitch variations

### 8.2 Meend Detection & Analysis

**Continuous Glide Detection**:
```python
def detect_meend(pitch_contour, min_duration=0.2, min_range=100):
    """Detect continuous pitch glides (meend)"""
    glides = []
    
    for segment in find_continuous_segments(pitch_contour):
        if segment.duration < min_duration:
            continue
            
        # Fit linear trend to detect consistent direction
        slope, r_squared = fit_linear_trend(segment.pitches)
        
        if abs(slope) > min_range/segment.duration and r_squared > 0.8:
            glide = MeendSegment(
                start_time=segment.start_time,
                end_time=segment.end_time,
                start_pitch=segment.pitches[0],
                end_pitch=segment.pitches[-1],
                smoothness=r_squared,
                rate=slope  # cents per second
            )
            glides.append(glide)
    
    return glides
```

**Glide Quality Assessment**:
- Smoothness: R² of linear fit to pitch trajectory
- Rate consistency: Variation in instantaneous glide rate
- Musical appropriateness: Start/end alignment with swara positions

### 8.3 Gamak Detection & Analysis

**Oscillatory Pattern Detection**:
```python
def detect_gamak(pitch_contour, min_cycles=2, freq_range=(2, 8)):
    """Detect oscillatory pitch movements (gamak)"""
    gamaks = []
    
    # Apply bandpass filter to isolate oscillatory components
    oscillatory_component = bandpass_filter(pitch_contour, freq_range)
    
    # Find regions with sustained oscillation
    for segment in find_oscillatory_regions(oscillatory_component):
        if count_cycles(segment) < min_cycles:
            continue
            
        gamak = GamakSegment(
            start_time=segment.start_time,
            end_time=segment.end_time,
            center_pitch=np.mean(segment.pitches),
            oscillation_rate=estimate_frequency(segment),
            amplitude=np.std(segment.pitches),
            regularity=compute_regularity_score(segment)
        )
        gamaks.append(gamak)
    
    return gamaks
```

**Gamak Quality Metrics**:
- Rate: Oscillations per second (typically 3-7 Hz for controlled gamak)
- Amplitude: Peak-to-peak pitch variation in cents
- Regularity: Consistency of oscillation period and amplitude
- Control: Distinction between intentional gamak and uncontrolled tremolo

### 8.4 Swara Transition Analysis

**Transition Smoothness**:
- Measure pitch trajectory between identified swara regions
- Quantify abruptness vs smoothness of swara changes
- Detect overshooting or undershooting target pitches

**Phrase Boundary Detection**:
- Identify natural phrase breaks using silence, breath marks, and pitch discontinuities
- Analyze phrase-level pitch patterns and melodic contours

## 9. Stage 7: Rhythm & Tempo Analysis (Vocal-Only)

### 9.1 Onset Detection

**Energy-Based Onset Detection**:
- Spectral flux analysis to identify note beginnings
- Adaptive thresholding based on local energy patterns
- Cross-validation with pitch change points

**Pitch-Based Onset Detection**:
- Significant pitch changes (>50 cents) as potential note onsets
- Combine with energy information for robust detection

### 9.2 Tempo Estimation Challenges

**Limitations in Vocal-Only Analysis**:
- No percussive reference for beat tracking
- Free-flow alap sections have no fixed tempo
- Rubato and expressive timing variations are musically intentional

**Contextual Tempo Analysis**:
```python
def analyze_vocal_rhythm(onset_times, context="structured"):
    """Analyze rhythm patterns with musical context awareness"""
    
    if context == "alap":
        # Free-flow analysis - look for phrase patterns, not beat
        return analyze_phrase_rhythm(onset_times)
    
    elif context == "structured":
        # Look for underlying pulse in structured compositions
        return estimate_underlying_tempo(onset_times)
    
    else:
        # General analysis with confidence weighting
        return analyze_rhythm_with_uncertainty(onset_times)
```

### 9.3 Rhythm Consistency Metrics

**Inter-Onset Interval Analysis**:
- Measure consistency of note spacing in structured sections
- Identify accelerando/ritardando patterns
- Quantify rhythmic stability over time

**Phrase-Level Rhythm**:
- Analyze longer rhythmic patterns across phrases
- Detect recurring rhythmic motifs
- Measure consistency of phrase timing

## 10. Stage 8: Breath Control & Endurance Indicators

### 10.1 Breath Break Detection

**Acoustic Signatures**:
- Brief energy bursts with noise-like spectral characteristics
- Rapid amplitude changes indicating inhalation
- Spectral patterns distinct from vocal content

**Phrase Length Analysis**:
```python
def analyze_breath_control(audio_segments, breath_markers):
    """Analyze breath control patterns"""
    
    phrase_lengths = []
    for i in range(len(breath_markers) - 1):
        phrase_duration = breath_markers[i+1] - breath_markers[i]
        phrase_lengths.append(phrase_duration)
    
    return {
        'average_phrase_length': np.mean(phrase_lengths),
        'phrase_length_consistency': 1.0 / (np.std(phrase_lengths) + 0.1),
        'longest_phrase': np.max(phrase_lengths),
        'breath_frequency': len(breath_markers) / total_duration
    }
```

### 10.2 Sustain Quality Analysis

**Decay Pattern Analysis**:
- Measure amplitude decay during sustained notes
- Identify premature decay indicating breath control issues
- Quantify vibrato stability throughout sustain

**Fatigue Indicators**:
- Progressive shortening of phrase lengths over session
- Increasing pitch instability in later recordings
- Reduced dynamic range indicating vocal fatigue

### 10.3 Endurance Metrics

**Session-Level Trends**:
- Track phrase length changes over time
- Monitor pitch accuracy degradation
- Identify optimal practice duration before fatigue onset

**Confidence Weighting**: All endurance metrics include confidence scores since they are probabilistic indicators rather than definitive measurements.

## 11. Stage 9: Noise Handling & Reliability Estimation

### 11.1 Frame-Level Confidence Scoring

**Multi-Factor Confidence**:
```python
def compute_frame_confidence(frame_data):
    """Compute overall confidence for a pitch frame"""
    
    factors = {
        'algorithm_agreement': compute_algorithm_agreement(frame_data),
        'signal_quality': assess_signal_quality(frame_data),
        'musical_continuity': check_musical_continuity(frame_data),
        'noise_level': estimate_noise_interference(frame_data)
    }
    
    # Weighted combination of confidence factors
    weights = {'algorithm_agreement': 0.4, 'signal_quality': 0.3, 
               'musical_continuity': 0.2, 'noise_level': 0.1}
    
    overall_confidence = sum(factors[k] * weights[k] for k in factors)
    return min(1.0, max(0.0, overall_confidence))
```

### 11.2 Unreliable Segment Detection

**Quality Indicators**:
- Low algorithm consensus (<0.5 agreement)
- High noise-to-signal ratio
- Excessive pitch jumping (>500 cents/frame)
- Clipping or distortion artifacts

**Exclusion Strategy**:
- Mark unreliable segments rather than deleting them
- Use confidence weighting in downstream analysis
- Provide user feedback about data quality issues

### 11.3 Environmental Noise Impact

**Noise Type Classification**:
- Broadband noise (fan, AC): Affects all frequencies, reduces overall confidence
- Tonal interference (tanpura, harmonium): May cause false pitch detection
- Impulsive noise (door slam, phone): Creates brief unreliable segments

**Mitigation Strategies**:
- Spectral masking detection for tonal interference
- Impulse detection and segment exclusion
- Adaptive confidence weighting based on noise characteristics

## 12. Stage 10: Feature Validation & Quality Control

### 12.1 Sanity Checks

**Pitch Range Validation**:
```python
def validate_pitch_range(pitch_contour, expected_range=(80, 800)):
    """Validate that detected pitches fall within reasonable vocal range"""
    
    valid_pitches = [p for p in pitch_contour if expected_range[0] <= p <= expected_range[1]]
    validity_ratio = len(valid_pitches) / len(pitch_contour)
    
    if validity_ratio < 0.8:
        return ValidationResult(
            passed=False,
            message=f"Only {validity_ratio:.1%} of pitches in valid range",
            recommendation="Check microphone setup and recording quality"
        )
    
    return ValidationResult(passed=True)
```

**Jump Detection**:
- Flag pitch changes >300 cents between adjacent frames
- Distinguish musical jumps (octave leaps) from detection errors
- Use musical context and confidence scores for disambiguation

**Consistency Checks**:
- Verify that feature extraction results are internally consistent
- Check that ornament detection aligns with pitch contour characteristics
- Validate that rhythm analysis matches detected note onsets

### 12.2 Cross-Algorithm Validation

**Algorithm Comparison**:
- Compare results across different pitch detection algorithms
- Flag significant disagreements for manual review
- Use ensemble methods to improve overall accuracy

**Historical Consistency**:
- Compare current analysis with previous sessions from same user
- Flag unusual patterns that might indicate analysis errors
- Maintain user-specific baselines for validation

### 12.3 Musical Validity Checks

**Raga Conformance** (when raga is specified):
- Check that detected swaras align with raga characteristics
- Flag potential raga violations for user confirmation
- Distinguish intentional exploration from detection errors

**Ornament Plausibility**:
- Verify that detected meend and gamak have realistic characteristics
- Check duration, range, and smoothness parameters
- Flag implausible ornaments for review

## 13. Stage 11: Output Feature Specification

### 13.1 Frame-Level Features (High Resolution)

```python
FrameLevelFeatures {
    # Temporal
    timestamp: FLOAT (seconds from recording start)
    frame_duration: FLOAT (typically 0.023s)
    
    # Pitch Information
    consensus_frequency: FLOAT (Hz, 0 if unvoiced)
    consensus_confidence: FLOAT (0-1)
    sa_relative_cents: FLOAT (continuous pitch representation)
    
    # Algorithm Details
    pyin_frequency: FLOAT
    pyin_confidence: FLOAT
    yin_frequency: FLOAT
    yin_confidence: FLOAT
    autocorr_frequency: FLOAT
    autocorr_confidence: FLOAT
    
    # Quality Indicators
    voiced_probability: FLOAT (0-1)
    noise_level: FLOAT (dB)
    signal_quality: FLOAT (0-1)
    
    # Musical Context
    estimated_swara: STRING (when determinable)
    swara_confidence: FLOAT (0-1)
    ornament_type: ENUM (none, meend, gamak, andolan)
}
```

### 13.2 Segment-Level Summaries

```python
SegmentLevelFeatures {
    # Temporal Boundaries
    start_time: FLOAT (seconds)
    end_time: FLOAT (seconds)
    duration: FLOAT (seconds)
    
    # Segment Classification
    segment_type: ENUM (sustained_note, meend, gamak, silence, breath, uncertain)
    primary_swara: STRING (most prominent swara)
    swara_stability: FLOAT (0-1)
    
    # Pitch Statistics
    mean_pitch_cents: FLOAT
    pitch_std_cents: FLOAT
    pitch_range_cents: FLOAT
    pitch_drift_rate: FLOAT (cents/second)
    
    # Quality Metrics
    average_confidence: FLOAT (0-1)
    data_completeness: FLOAT (0-1, fraction of reliable frames)
    
    # Ornament Characteristics (when applicable)
    ornament_rate: FLOAT (Hz, for gamak)
    ornament_amplitude: FLOAT (cents, for gamak)
    glide_smoothness: FLOAT (0-1, for meend)
}
```

### 13.3 Recording-Level Aggregates

```python
RecordingLevelFeatures {
    # Overall Statistics
    total_duration: FLOAT (seconds)
    voiced_duration: FLOAT (seconds)
    silence_duration: FLOAT (seconds)
    
    # Pitch Summary
    pitch_range_cents: FLOAT (total range covered)
    most_stable_pitch: FLOAT (cents, most frequently sustained)
    average_pitch_accuracy: FLOAT (0-1, deviation from expected swaras)
    
    # Ornament Summary
    meend_count: INTEGER
    gamak_count: INTEGER
    average_meend_duration: FLOAT (seconds)
    average_gamak_rate: FLOAT (Hz)
    
    # Quality Summary
    overall_confidence: FLOAT (0-1)
    reliable_data_percentage: FLOAT (0-1)
    noise_level_db: FLOAT
    
    # Breath Control
    average_phrase_length: FLOAT (seconds)
    breath_frequency: FLOAT (breaths per minute)
    sustain_quality_score: FLOAT (0-1)
    
    # Fatigue Indicators
    pitch_stability_trend: FLOAT (change over time)
    phrase_length_trend: FLOAT (change over time)
    accuracy_trend: FLOAT (change over time)
}
```

## 14. Libraries, Algorithms & Offline Constraints

### 14.1 Core Python Libraries

**librosa** (v0.10+):
- Primary audio processing and feature extraction
- Robust pitch detection algorithms (pYIN)
- Spectral analysis and onset detection
- Justification: Mature, well-documented, optimized for music analysis

**scipy** (v1.9+):
- Signal processing functions (filtering, interpolation)
- Statistical analysis and validation
- Optimization routines for parameter estimation
- Justification: Fundamental scientific computing, stable API

**numpy** (v1.21+):
- Efficient array operations for time-series data
- Mathematical computations and statistical analysis
- Justification: Foundation for all numerical processing

**soundfile** (v0.10+):
- Audio file I/O with format flexibility
- Metadata extraction and validation
- Justification: Reliable, supports multiple formats without external dependencies

### 14.2 Algorithm Selection Rationale

**pYIN for Primary Pitch Detection**:
- Probabilistic output provides confidence estimates essential for reliability assessment
- Robust performance on vocal audio with vibrato and ornaments
- Good handling of pitch continuity in meend passages
- Established track record in music information retrieval research

**YIN for Secondary Validation**:
- Different algorithmic approach provides independent validation
- Complementary strengths to pYIN in certain acoustic conditions
- Well-understood algorithm with clear failure modes

**Custom Autocorrelation for Tertiary Check**:
- Simple, transparent algorithm that can be fully understood and debugged
- Useful for detecting octave errors and providing additional confidence
- Can be optimized for specific characteristics of Indian classical vocals

### 14.3 Offline Operation Requirements

**No Cloud Dependencies**:
- All algorithms implemented locally using open-source libraries
- No API calls to external services for pitch detection or analysis
- Complete functionality available without internet connection

**No Pre-trained Models**:
- Avoid machine learning models that require training data or cloud inference
- Use signal processing algorithms with deterministic, explainable behavior
- Ensure all processing can be understood and validated by musicians

**Local Resource Management**:
- Efficient memory usage for long recordings (up to 2 hours)
- Disk-based processing for very large files
- Configurable processing parameters for different hardware capabilities

## 15. Validation & Benchmarking Strategy

### 15.1 Synthetic Test Signals

**Pure Tone Sweeps**:
- Linear frequency sweeps to test pitch tracking accuracy
- Exponential sweeps to test rapid pitch changes
- Known ground truth for quantitative accuracy assessment

**Simulated Ornaments**:
- Synthetic meend with controlled glide rates and smoothness
- Artificial gamak with precise oscillation characteristics
- Validation of ornament detection algorithms against known parameters

**Noise Robustness Tests**:
- Clean signals with added noise at various SNR levels
- Different noise types (white, pink, environmental recordings)
- Quantify degradation of accuracy with noise level

### 15.2 Reference Vocal Recordings

**Expert Recordings**:
- High-quality recordings from accomplished musicians
- Manual annotation of swaras, ornaments, and phrase boundaries
- Ground truth for musical validity of analysis results

**Controlled Practice Recordings**:
- Recordings of specific exercises (akar, alankar) with known structure
- Multiple takes of same material for consistency testing
- Validation of session-to-session analysis reliability

### 15.3 Cross-Algorithm Consistency

**Algorithm Agreement Metrics**:
- Measure correlation between different pitch detection algorithms
- Identify conditions where algorithms disagree significantly
- Use disagreement as indicator of analysis uncertainty

**Temporal Consistency**:
- Verify that similar musical passages produce similar analysis results
- Check consistency of ornament detection across repetitions
- Validate that user-specific patterns remain stable over time

### 15.4 Human-Verified Spot Checks

**Expert Validation**:
- Regular review of analysis results by qualified Indian classical musicians
- Feedback on musical accuracy of swara identification and ornament detection
- Validation that analysis aligns with traditional musical understanding

**User Feedback Integration**:
- Mechanism for users to flag incorrect analysis results
- Collection of user corrections to improve algorithm parameters
- Continuous refinement based on real-world usage patterns

### 15.5 Musical Correctness Metrics

**Shruti Accuracy**:
- Validation against known shruti positions in different ragas
- Measurement of detection accuracy for microtonal variations
- Comparison with expert human perception of pitch accuracy

**Ornament Authenticity**:
- Verification that detected ornaments match traditional characteristics
- Validation of ornament timing, amplitude, and musical context
- Expert assessment of ornament quality metrics

**Contextual Appropriateness**:
- Check that analysis results make sense within raga framework
- Validation of swara transitions and melodic patterns
- Assessment of musical logic in detected phrase structures

## 16. Failure Cases & Mitigation Strategies

### 16.1 Common Failure Modes

**Octave Errors**:
- **Cause**: Harmonic confusion in pitch detection algorithms
- **Detection**: Cross-algorithm comparison and spectral analysis
- **Mitigation**: Multi-algorithm consensus with harmonic validation

**Noise Interference**:
- **Cause**: Environmental noise, tanpura drone, or recording artifacts
- **Detection**: SNR analysis and spectral masking detection
- **Mitigation**: Confidence weighting and segment exclusion

**Rapid Ornament Confusion**:
- **Cause**: Fast gamak or complex ornaments exceeding algorithm resolution
- **Detection**: High pitch variance with low confidence scores
- **Mitigation**: Specialized ornament detection algorithms and manual review flags

**Reference Sa Drift**:
- **Cause**: Vocal fatigue, temperature changes, or microphone movement
- **Detection**: Systematic pitch distribution shifts over time
- **Mitigation**: Adaptive Sa tracking with user confirmation

### 16.2 Graceful Degradation

**Partial Analysis**:
- Continue processing even when some algorithms fail
- Provide results with appropriate confidence weighting
- Clear indication of analysis limitations to user

**Quality-Based Filtering**:
- Exclude low-quality segments from aggregate statistics
- Maintain raw data for potential future reprocessing
- Transparent reporting of data exclusion decisions

**User Feedback Integration**:
- Mechanism for users to correct obvious errors
- Learning from corrections to improve future analysis
- Balance between automation and user control

### 16.3 Error Recovery

**Reprocessing Capability**:
- All processing stages can be re-run with different parameters
- Version control for algorithm improvements
- Selective reprocessing of problematic segments

**Manual Override Options**:
- User can specify correct Sa reference when auto-detection fails
- Manual annotation of segment boundaries and types
- Expert review mode for detailed analysis validation

**Fallback Strategies**:
- Simplified analysis when full processing fails
- Basic pitch tracking when ornament detection is unreliable
- Graceful handling of corrupted or incomplete data

## 17. Implementation Roadmap

### Phase 1: Core Pipeline (Months 1-3)
1. Audio ingestion and basic validation
2. Single-algorithm pitch detection (pYIN)
3. Sa-relative conversion and basic metrics
4. Simple feature storage and retrieval

### Phase 2: Robustness (Months 4-6)
1. Multi-algorithm consensus system
2. Comprehensive confidence scoring
3. Noise handling and quality control
4. Validation framework and testing

### Phase 3: Musical Intelligence (Months 7-9)
1. Advanced ornament detection (meend, gamak)
2. Breath control and endurance analysis
3. Musical context awareness
4. Expert validation and refinement

### Phase 4: Optimization (Months 10-12)
1. Performance optimization for long recordings
2. Advanced validation and error recovery
3. User feedback integration
4. Comprehensive documentation and testing

This audio processing design provides a robust foundation for accurate analysis of Indian classical music practice, balancing technical sophistication with musical authenticity while maintaining the transparency and reliability required for serious musical development tracking.