# Riyaz Tracker: Core Data Model Design

## Executive Summary

This document defines the comprehensive data model for Riyaz Tracker, a local-first system for long-term Indian classical music practice analysis. The model separates raw data, extracted features, and derived metrics to enable accurate musical analysis, longitudinal tracking, and future extensibility while maintaining offline-first operation and privacy preservation.

## 1. Design Philosophy & Principles

### 1.1 Separation of Concerns
The data model employs a layered architecture that cleanly separates:
- **Raw Evidence**: Immutable audio recordings and session metadata
- **Extracted Features**: Recomputable musical characteristics derived from audio
- **Derived Metrics**: Analytical scores and assessments computed from features
- **Subjective Input**: Human reflection and self-assessment data

### 1.2 Temporal Integrity
All data includes precise timestamps and versioning to support:
- Longitudinal analysis across practice periods
- Algorithm evolution and recomputation
- Correlation between objective metrics and subjective experience

### 1.3 Musical Authenticity
The model reflects how musicians actually practice, capturing:
- Multiple practice types within sessions
- Raga transitions and modulations
- Contextual factors affecting performance
- Both technical accuracy and artistic expression

## 2. Core Conceptual Entities

### A. Riyaz Session (Daily Practice Unit)

**Purpose**: Represents one complete practice session as the fundamental unit of musical development tracking.

#### Schema Definition
```
RiyazSession {
    session_id: UUID (Primary Key)
    date: DATE (Practice date)
    start_time: TIMESTAMP (Session beginning)
    end_time: TIMESTAMP (Session conclusion)
    total_duration_minutes: INTEGER (Wall clock time)
    active_singing_duration_minutes: INTEGER (Actual vocalization time)
    
    // Musical Context
    primary_raga: STRING (Main raga practiced)
    secondary_ragas: JSON_ARRAY (Additional ragas explored)
    reference_sa: FLOAT (Hz, manual or auto-detected)
    tempo_range_min: INTEGER (BPM, slowest practiced)
    tempo_range_max: INTEGER (BPM, fastest practiced)
    
    // Practice Structure
    practice_types: JSON_ARRAY (akar, alankar, bandish, sargam, taan, etc.)
    saptak_focus: ENUM (mandra, madhya, taar, mixed)
    
    // Environmental Context
    time_of_day: ENUM (early_morning, morning, afternoon, evening, night)
    physical_state: ENUM (fresh, normal, tired, unwell)
    mental_focus: INTEGER (1-10 scale)
    practice_location: STRING (home, studio, etc.)
    
    // Metadata
    created_at: TIMESTAMP
    updated_at: TIMESTAMP
    schema_version: INTEGER
}
```

#### Musical Rationale
- **Date/Time Boundaries**: Essential for circadian rhythm analysis and practice consistency tracking
- **Duration Separation**: Distinguishes between practice discipline (total time) and vocal stamina (active singing)
- **Raga Context**: Primary raga enables raga-specific analysis; secondary ragas capture exploration and transitions
- **Reference Sa**: Critical for accurate pitch analysis and comparison across sessions
- **Tempo Ranges**: Captures the dynamic nature of practice, from slow exploration to fast passages
- **Practice Types**: Enables analysis of different skill development approaches
- **Environmental Factors**: Accounts for external influences on vocal performance

### B. Audio Recording Metadata

**Purpose**: Manages immutable audio evidence while providing structured access to recording segments.

#### Schema Definition
```
AudioRecording {
    recording_id: UUID (Primary Key)
    session_id: UUID (Foreign Key -> RiyazSession)
    
    // File Management
    file_path: STRING (Relative to data root)
    file_size_bytes: BIGINT
    file_format: ENUM (wav, flac, m4a)
    sample_rate: INTEGER (Hz)
    bit_depth: INTEGER
    channels: INTEGER
    
    // Recording Context
    take_number: INTEGER (Multiple attempts of same segment)
    segment_type: ENUM (warmup, main_practice, cooldown, experiment)
    segment_focus: STRING (specific exercise or composition)
    saptak_range: ENUM (mandra, madhya, taar, mixed)
    
    // Timing
    start_offset_seconds: FLOAT (Within session)
    duration_seconds: FLOAT
    
    // Quality Indicators
    peak_amplitude: FLOAT
    rms_level: FLOAT
    clipping_detected: BOOLEAN
    noise_floor_db: FLOAT
    
    // Metadata
    recorded_at: TIMESTAMP
    processing_status: ENUM (raw, processed, archived)
    checksum: STRING (File integrity verification)
}
```

#### Technical Rationale
- **Immutable Evidence**: Audio files are never modified, ensuring analytical reproducibility
- **Flexible Segmentation**: Supports both continuous recording and targeted practice segments
- **Quality Metrics**: Enables automatic filtering of poor-quality recordings from analysis
- **File Integrity**: Checksums prevent corruption in long-term storage
- **Processing Status**: Tracks analytical pipeline progress

### C. Extracted Musical Features (Low-Level, Recomputable)

**Purpose**: Stores recomputable musical characteristics extracted from audio, enabling multiple analytical approaches without re-recording.

#### Schema Definition
```
PitchContour {
    contour_id: UUID (Primary Key)
    recording_id: UUID (Foreign Key -> AudioRecording)
    extraction_algorithm: STRING (yin, pyin, autocorr, etc.)
    algorithm_version: STRING
    
    // Time Series Data (stored as compressed arrays)
    timestamps: BLOB (Float array, seconds)
    frequencies: BLOB (Float array, Hz)
    confidences: BLOB (Float array, 0-1)
    
    // Derived Annotations
    detected_swaras: JSON_ARRAY (time-aligned swara labels)
    note_onsets: BLOB (Float array, seconds)
    note_offsets: BLOB (Float array, seconds)
    
    // Quality Metrics
    voiced_percentage: FLOAT (0-1)
    pitch_stability_score: FLOAT (0-1)
    
    extracted_at: TIMESTAMP
}

SpectralFeatures {
    features_id: UUID (Primary Key)
    recording_id: UUID (Foreign Key -> AudioRecording)
    
    // Spectral Characteristics
    spectral_centroid: BLOB (Float array over time)
    spectral_rolloff: BLOB (Float array over time)
    zero_crossing_rate: BLOB (Float array over time)
    mfcc_coefficients: BLOB (2D Float array, time x coefficients)
    
    // Amplitude Features
    rms_energy: BLOB (Float array over time)
    amplitude_envelope: BLOB (Float array over time)
    
    // Breath and Silence Detection
    silence_segments: JSON_ARRAY (start/end timestamps)
    breath_markers: JSON_ARRAY (timestamps)
    
    extracted_at: TIMESTAMP
}
```

#### Analytical Rationale
- **Algorithm Versioning**: Enables comparison of extraction methods and reprocessing with improved algorithms
- **Compressed Storage**: Large time-series arrays stored efficiently as binary data
- **Multiple Feature Types**: Supports diverse analytical approaches (pitch, timbre, rhythm)
- **Quality Indicators**: Enables automatic filtering and confidence weighting
- **Time Alignment**: All features maintain precise temporal correspondence

### D. Musical Accuracy & Stability Metrics

**Purpose**: Stores computed analytical metrics at multiple temporal granularities to support both immediate feedback and long-term trend analysis.

#### Schema Definition
```
SessionMetrics {
    metrics_id: UUID (Primary Key)
    session_id: UUID (Foreign Key -> RiyazSession)
    computation_algorithm: STRING
    algorithm_version: STRING
    
    // Pitch Accuracy (per raga/swara)
    swara_accuracy_stats: JSON_OBJECT {
        "Sa": {"mean_deviation_cents": float, "std_deviation": float, "hit_rate": float},
        "Re": {...}, // etc for all swaras
    }
    
    // Stability Metrics
    sustained_note_stability: FLOAT (0-1, pitch consistency during holds)
    transition_smoothness: FLOAT (0-1, glide quality between swaras)
    vibrato_consistency: FLOAT (0-1, ornament regularity)
    
    // Temporal Metrics
    rhythm_consistency: FLOAT (0-1, tempo maintenance)
    phrase_timing_accuracy: FLOAT (0-1, musical phrasing)
    
    // Fatigue Indicators
    pitch_drift_over_time: FLOAT (cents/minute)
    amplitude_decay_rate: FLOAT (dB/minute)
    accuracy_degradation: FLOAT (change from start to end)
    
    // Aggregate Scores
    technical_proficiency_score: FLOAT (0-100)
    musical_expression_score: FLOAT (0-100)
    overall_session_score: FLOAT (0-100)
    
    computed_at: TIMESTAMP
}

RecordingMetrics {
    metrics_id: UUID (Primary Key)
    recording_id: UUID (Foreign Key -> AudioRecording)
    
    // Fine-grained Analysis
    note_level_accuracy: JSON_ARRAY (per-note deviation measurements)
    ornament_detection: JSON_ARRAY (meend, gamak, andolan instances)
    breath_management_score: FLOAT (0-1)
    
    // Comparative Metrics
    improvement_from_previous: FLOAT (delta from last similar recording)
    consistency_with_session: FLOAT (alignment with session averages)
    
    computed_at: TIMESTAMP
}
```

#### Analytical Rationale
- **Multi-granular Analysis**: Supports both detailed note-level and session-level insights
- **Raga-specific Metrics**: Accuracy measured against appropriate musical context
- **Fatigue Detection**: Identifies practice limits and optimal session lengths
- **Comparative Scoring**: Enables progress tracking and plateau identification
- **Versioned Computation**: Allows metric refinement without losing historical context

### E. Subjective Self-Assessment & Reflection

**Purpose**: Captures human insight and subjective experience to complement objective metrics and provide holistic practice understanding.

#### Schema Definition
```
SubjectiveAssessment {
    assessment_id: UUID (Primary Key)
    session_id: UUID (Foreign Key -> RiyazSession)
    
    // Physical State
    vocal_condition: ENUM (excellent, good, average, poor, strained)
    breath_control_feeling: INTEGER (1-10 scale)
    throat_comfort: INTEGER (1-10 scale)
    physical_tension: INTEGER (1-10 scale, reverse scored)
    
    // Mental State
    concentration_level: INTEGER (1-10 scale)
    musical_satisfaction: INTEGER (1-10 scale)
    emotional_connection: INTEGER (1-10 scale)
    practice_motivation: INTEGER (1-10 scale)
    
    // Specific Observations
    noted_improvements: TEXT (free-form reflection)
    identified_challenges: TEXT (specific difficulties encountered)
    breakthrough_moments: TEXT (insights or achievements)
    technical_focus_areas: JSON_ARRAY (specific skills worked on)
    
    // Goals and Intentions
    session_goals_met: BOOLEAN
    next_session_intentions: TEXT
    
    // Metadata
    assessment_time: TIMESTAMP (when reflection was recorded)
    assessment_delay_minutes: INTEGER (time between session end and reflection)
}
```

#### Complementary Value Rationale
- **Subjective-Objective Correlation**: Enables identification of when feelings align with or diverge from measured performance
- **Contextual Understanding**: Provides explanatory context for metric variations
- **Goal Tracking**: Supports intentional practice and progress awareness
- **Emotional Intelligence**: Captures the artistic and emotional dimensions of musical development
- **Timing Sensitivity**: Assessment delay tracking helps weight the reliability of subjective input

## 3. Derived & Cached Analytics

### Purpose
Pre-computed analytical summaries that enable efficient querying and visualization while remaining reproducible from source data.

### Schema Definitions

```
DailySummary {
    summary_id: UUID (Primary Key)
    date: DATE
    practitioner_id: UUID (for multi-user support)
    
    // Aggregate Session Data
    total_practice_minutes: INTEGER
    session_count: INTEGER
    primary_ragas_practiced: JSON_ARRAY
    
    // Performance Averages
    avg_technical_score: FLOAT
    avg_musical_expression: FLOAT
    avg_pitch_accuracy: FLOAT
    avg_stability_score: FLOAT
    
    // Consistency Indicators
    session_consistency: FLOAT (variance between sessions)
    raga_focus_consistency: FLOAT (depth vs breadth)
    
    // Subjective Averages
    avg_satisfaction: FLOAT
    avg_vocal_condition: FLOAT
    avg_concentration: FLOAT
    
    computed_at: TIMESTAMP
    source_data_version: STRING
}

RollingAverages {
    average_id: UUID (Primary Key)
    end_date: DATE
    window_days: INTEGER (7, 30, 90, 365)
    
    // Trend Metrics
    technical_trend: FLOAT (slope of improvement)
    consistency_trend: FLOAT
    practice_frequency_trend: FLOAT
    
    // Comparative Metrics
    percentile_rank_technical: FLOAT (vs historical self)
    percentile_rank_consistency: FLOAT
    
    computed_at: TIMESTAMP
}

ConsistencyIndices {
    index_id: UUID (Primary Key)
    measurement_period: DATERANGE
    
    // Temporal Consistency
    practice_frequency_score: FLOAT (regularity of sessions)
    session_length_consistency: FLOAT (duration stability)
    time_of_day_consistency: FLOAT (schedule regularity)
    
    // Musical Consistency
    raga_focus_consistency: FLOAT (depth vs exploration)
    technical_consistency: FLOAT (performance stability)
    improvement_rate_consistency: FLOAT (steady vs erratic progress)
    
    computed_at: TIMESTAMP
}
```

### Caching Strategy Rationale
- **Performance Optimization**: Complex analytical queries pre-computed for responsive user experience
- **Trend Analysis**: Rolling windows enable pattern recognition across multiple time scales
- **Reproducibility**: All cached data includes source version tracking for recomputation
- **Incremental Updates**: New data triggers selective cache updates rather than full recomputation

## 4. Relationships & Data Integrity

### 4.1 Entity Relationships

```
RiyazSession (1) -> (N) AudioRecording
AudioRecording (1) -> (1) PitchContour
AudioRecording (1) -> (1) SpectralFeatures
AudioRecording (1) -> (N) RecordingMetrics
RiyazSession (1) -> (1) SessionMetrics
RiyazSession (1) -> (1) SubjectiveAssessment
RiyazSession (N) -> (1) DailySummary (by date)
```

### 4.2 Indexing Strategy

**Primary Indices**:
- `RiyazSession.date` - Temporal queries
- `AudioRecording.session_id` - Session-based lookups
- `SessionMetrics.session_id` - Performance analysis
- `DailySummary.date` - Trend analysis

**Composite Indices**:
- `(RiyazSession.date, primary_raga)` - Raga-specific progress tracking
- `(SessionMetrics.session_id, computation_algorithm)` - Algorithm comparison
- `(AudioRecording.session_id, segment_type)` - Practice type analysis

### 4.3 Data Integrity Constraints

**Temporal Consistency**:
- `AudioRecording.start_offset + duration <= RiyazSession.total_duration`
- `SubjectiveAssessment.assessment_time >= RiyazSession.end_time`

**Musical Validity**:
- `reference_sa` must be within reasonable vocal range (80-400 Hz)
- `tempo_range_max >= tempo_range_min`
- All score fields constrained to valid ranges (0-1 or 0-100)

**Referential Integrity**:
- Cascade deletion: Session deletion removes all dependent recordings and metrics
- Orphan prevention: Metrics cannot exist without corresponding source data

## 5. Storage Strategy

### 5.1 Relational Database (SQLite)

**Stored in Database**:
- All entity metadata and relationships
- Scalar metrics and scores
- JSON-structured data (raga lists, swara statistics)
- Temporal indices and foreign keys

**Rationale**: SQLite provides ACID compliance, efficient querying, and zero-configuration deployment suitable for local-first operation.

### 5.2 Filesystem Storage

**Audio Files**:
- Location: `data/audio/raw/YYYY/MM/DD/`
- Format: Lossless (WAV/FLAC) for analytical accuracy
- Naming: `{session_id}_{recording_id}_{take_number}.wav`

**Time-Series Arrays**:
- Location: `data/cache/pitch_curves/` and `data/cache/feature_vectors/`
- Format: NumPy binary (.npy) for efficient array operations
- Compression: LZ4 for fast decompression during analysis

**Derived Visualizations**:
- Location: `data/cache/spectrograms/`
- Format: PNG for quick display, with metadata sidecars

### 5.3 Format Justification

**Time-Series Data**: Binary array storage chosen over database BLOBs for:
- Efficient numerical computation with NumPy/SciPy
- Reduced database size and improved query performance
- Direct memory mapping for large datasets

**Audio Storage**: Filesystem chosen over database for:
- Standard audio tool compatibility
- Efficient streaming during playback
- Simplified backup and archival processes

**Metadata vs Content**: Clear separation enables:
- Fast metadata queries without loading large content
- Independent backup strategies for different data types
- Flexible content migration without schema changes

## 6. Design Constraints Compliance

### 6.1 Offline-Only Operation
- **No Network Dependencies**: All data stored locally with no cloud synchronization
- **Self-Contained Analysis**: All algorithms and reference data embedded in application
- **Local File References**: Absolute paths avoided; all references relative to data root

### 6.2 Local Disk Durability
- **Atomic Writes**: Database transactions ensure consistency during power failures
- **Checksums**: Audio file integrity verification prevents silent corruption
- **Incremental Backups**: Daily differential backups minimize data loss risk

### 6.3 Minimal Corruption Risk
- **Write-Ahead Logging**: SQLite WAL mode for crash recovery
- **Immutable Audio**: Original recordings never modified, only copied
- **Version Tracking**: Schema versions enable safe migration and rollback

### 6.4 No Vendor Lock-in
- **Open Formats**: SQLite, WAV/FLAC, JSON, NumPy arrays all have open specifications
- **Standard Tools**: Data accessible with common audio and database tools
- **Export Capabilities**: Full data export to portable formats (CSV, JSON, audio files)

## 7. Future Extensibility

### 7.1 Schema Evolution
- **Version Fields**: All entities include schema version for migration tracking
- **JSON Flexibility**: Structured JSON fields allow new attributes without schema changes
- **Algorithm Versioning**: Multiple analysis versions can coexist during transitions

### 7.2 Multi-User Support
- **Practitioner ID**: Ready for multi-user extension with minimal schema changes
- **Isolation**: User data naturally partitioned by practitioner_id
- **Comparison**: Framework supports cross-user analysis for teaching applications

### 7.3 Advanced Analytics
- **Machine Learning**: Feature extraction design supports ML model training
- **Research Integration**: Data model suitable for academic research collaboration
- **Teacher Dashboard**: Metrics structure enables instructor oversight and guidance

## 8. Implementation Priorities

### Phase 1: Core Foundation
1. RiyazSession and AudioRecording entities
2. Basic PitchContour extraction and storage
3. Simple SessionMetrics computation
4. SubjectiveAssessment capture

### Phase 2: Analytics Layer
1. DailySummary and RollingAverages computation
2. Advanced SpectralFeatures extraction
3. ConsistencyIndices calculation
4. Trend analysis capabilities

### Phase 3: Intelligence Layer
1. Comparative analysis across time periods
2. Plateau detection and breakthrough identification
3. Personalized practice recommendations
4. Advanced visualization and reporting

This data model provides a robust foundation for the Riyaz Tracker system, balancing analytical depth with practical implementation constraints while maintaining the flexibility needed for long-term musical development tracking.