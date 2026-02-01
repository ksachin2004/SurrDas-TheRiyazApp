# Riyaz Tracker: Initial System Architecture Design

## Executive Summary

This document defines the initial system architecture for Riyaz Tracker, a local-first analytical companion for Indian classical music practice. The architecture prioritizes modularity, testability, and musical authenticity while maintaining strict offline operation and privacy preservation.

## 1. High-Level Architectural Overview

### 1.1 Layered Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    UX Layer                                 │
│  (Practice Interface, Reflection, Visualization)           │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│                 Feedback Engine                             │
│  (Progress Analysis, Recommendations, Narratives)          │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│              Evaluation & Scoring                           │
│  (Musical Assessment, Trend Analysis, Confidence)          │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│             Feature Extraction                              │
│  (Pitch Analysis, Ornament Detection, Musical Features)    │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│              Audio Processing                               │
│  (Pitch Detection, Preprocessing, Quality Assessment)      │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│               Audio Capture                                 │
│  (Recording, Segmentation, Metadata Collection)            │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│                Data Storage                                 │
│  (Sessions, Audio Files, Features, Metrics, Cache)         │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 Core Design Principles

**Separation of Concerns**: Each layer has distinct responsibilities with clear interfaces
**Replaceability**: Components can be swapped without cascading changes
**Testability**: Each module can be tested in isolation with mock dependencies
**Musical Authenticity**: All decisions prioritize musical correctness over technical optimization
**Local-First**: No cloud dependencies or network requirements for core functionality

## 2. Major Subsystem Definitions

### 2.1 Audio Capture Subsystem

**Purpose**: Manage audio recording, session boundaries, and metadata collection

**Core Responsibilities**:
- Audio device management and configuration
- Real-time recording with quality monitoring
- Session boundary detection and management
- Environmental context capture (noise profiling, device characteristics)
- File format handling and storage organization

**Key Components**:
- `AudioDeviceManager`: Hardware interface and configuration
- `RecordingEngine`: Core recording functionality with quality monitoring
- `SessionManager`: Practice session lifecycle management
- `MetadataCollector`: Context and environmental data gathering
- `FileOrganizer`: Storage structure and naming conventions

**Interfaces**:
- Input: User recording commands, device configuration
- Output: Audio files, session metadata, quality indicators
- Dependencies: Operating system audio APIs, file system

**Synchronization**: Synchronous for user interactions, asynchronous for background recording

### 2.2 Audio Processing Subsystem

**Purpose**: Convert raw audio into reliable pitch and spectral features

**Core Responsibilities**:
- Multi-algorithm pitch detection with consensus mechanisms
- Audio quality assessment and confidence scoring
- Preprocessing (normalization, noise profiling, silence detection)
- Sa-relative pitch mapping and calibration
- Temporal smoothing and artifact removal

**Key Components**:
- `PitchDetectionEngine`: Multi-algorithm pitch extraction (pYIN, YIN, autocorrelation)
- `AudioPreprocessor`: Normalization, filtering, quality enhancement
- `ConsensusBuilder`: Algorithm agreement and confidence assessment
- `SaCalibrator`: Reference pitch establishment and drift correction
- `QualityAssessor`: Audio and analysis quality evaluation

**Interfaces**:
- Input: Raw audio files, Sa reference, quality thresholds
- Output: Pitch contours, confidence scores, quality metrics
- Dependencies: librosa, scipy, numpy, soundfile

**Synchronization**: Batch-based processing with progress reporting

### 2.3 Feature Extraction Subsystem

**Purpose**: Transform pitch data into musically meaningful characteristics

**Core Responsibilities**:
- Swara identification and stability measurement
- Ornament detection and quality assessment (meend, gamak, andolan)
- Breath control and endurance analysis
- Phrase boundary detection and segmentation
- Musical context interpretation

**Key Components**:
- `SwaraAnalyzer`: Pitch-to-swara mapping with raga context
- `OrnamentDetector`: Meend, gamak, and andolan identification
- `StabilityAnalyzer`: Sustained note and transition quality
- `BreathAnalyzer`: Phrase length and breath control assessment
- `PhraseSegmenter`: Musical boundary detection

**Interfaces**:
- Input: Pitch contours, raga context, confidence weights
- Output: Musical features, ornament instances, stability metrics
- Dependencies: Audio Processing subsystem, raga knowledge base

**Synchronization**: Batch-based with incremental processing capability

### 2.4 Evaluation & Scoring Subsystem

**Purpose**: Convert musical features into interpretable progress indicators

**Core Responsibilities**:
- Multi-dimensional evaluation across six core aspects
- Raga-specific scoring with traditional knowledge integration
- Personal baseline establishment and adaptive normalization
- Confidence-weighted assessment with uncertainty handling
- Trend analysis and plateau detection

**Key Components**:
- `DimensionalEvaluator`: Six-aspect scoring framework
- `RagaContextEngine`: Traditional knowledge application
- `BaselineManager`: Personal normalization and adaptation
- `ConfidenceWeighter`: Uncertainty propagation and handling
- `TrendAnalyzer`: Long-term pattern recognition

**Interfaces**:
- Input: Musical features, raga context, historical baselines
- Output: Dimensional scores, confidence levels, trend indicators
- Dependencies: Feature Extraction subsystem, raga knowledge base

**Synchronization**: Batch-based with real-time trend updates

### 2.5 Data Storage Subsystem

**Purpose**: Manage persistent data with integrity and efficient access

**Core Responsibilities**:
- Session and recording metadata management
- Audio file organization and integrity verification
- Feature and metric storage with versioning
- Cache management for derived data
- Backup and recovery mechanisms

**Key Components**:
- `DatabaseManager`: SQLite-based relational data management
- `FileSystemManager`: Audio and cache file organization
- `VersionManager`: Schema and algorithm version tracking
- `CacheManager`: Derived data storage and invalidation
- `BackupManager`: Data protection and recovery

**Interfaces**:
- Input: All subsystem data for persistence
- Output: Stored data retrieval and integrity verification
- Dependencies: SQLite, file system, compression libraries

**Synchronization**: Synchronous for metadata, asynchronous for large files

### 2.6 Feedback Engine Subsystem

**Purpose**: Transform analytical results into actionable guidance

**Core Responsibilities**:
- Progress narrative generation with encouraging language
- Practice recommendation synthesis
- Weakness identification with specific improvement suggestions
- Achievement recognition and motivation maintenance
- Teacher-discussion data preparation

**Key Components**:
- `NarrativeGenerator`: Human-readable progress stories
- `RecommendationEngine`: Practice guidance synthesis
- `ProgressTracker`: Achievement and milestone recognition
- `LanguageProcessor`: Musical terminology and encouraging tone
- `ExplanationBuilder`: Score traceability and transparency

**Interfaces**:
- Input: Evaluation results, historical trends, user preferences
- Output: Feedback narratives, recommendations, explanations
- Dependencies: Evaluation & Scoring subsystem, language templates

**Synchronization**: Batch-based with on-demand generation

### 2.7 Visualization Layer Subsystem

**Purpose**: Present analytical insights through calm, meaningful visual representations

**Core Responsibilities**:
- Pitch contour visualization with Sa-relative representation
- Progress trend charts with confidence indicators
- Session comparison and historical context display
- Ornament and stability pattern visualization
- Gentle color schemes avoiding harsh success/failure indicators

**Key Components**:
- `PitchVisualizer`: Contour and swara band display
- `TrendChartGenerator`: Progress and consistency visualization
- `ComparisonRenderer`: Historical and cross-session analysis
- `PatternVisualizer`: Ornament and musical pattern display
- `ThemeManager`: Consistent, calming visual design

**Interfaces**:
- Input: Processed features, evaluation results, user preferences
- Output: Visual components and interactive charts
- Dependencies: Charting libraries, UI framework

**Synchronization**: Synchronous for interactive elements

### 2.8 UX Layer Subsystem

**Purpose**: Provide seamless practice integration with minimal cognitive load

**Core Responsibilities**:
- One-touch practice session initiation
- Invisible interface during practice (no interruptions)
- Post-session reflection flow with gentle transitions
- Layered information architecture preventing overwhelm
- Settings and calibration management

**Key Components**:
- `SessionController`: Practice workflow orchestration
- `ReflectionInterface`: Post-practice assessment capture
- `SettingsManager`: User preferences and calibration
- `NavigationController`: Information layer management
- `NotificationManager`: Gentle, non-intrusive feedback

**Interfaces**:
- Input: User interactions, system events
- Output: Interface updates, user feedback collection
- Dependencies: All other subsystems for data and control

**Synchronization**: Synchronous for user interactions

## 3. Data Flow for Single Riyaz Session

### 3.1 Session Initiation Phase

```
1. User initiates practice session
   ↓
2. UX Layer → Audio Capture: Start recording request
   ↓
3. Audio Capture → Data Storage: Create session record
   ↓
4. Audio Capture → Audio Processing: Initialize quality monitoring
   ↓
5. Session metadata collection begins (raga, Sa reference, context)
```

### 3.2 Active Practice Phase

```
6. Audio Capture: Continuous recording with quality monitoring
   ↓
7. Audio Capture → Data Storage: Stream audio to file system
   ↓
8. Audio Capture → UX Layer: Quality indicators (if needed)
   ↓
9. Session continues with minimal system intervention
```

### 3.3 Session Completion Phase

```
10. User ends practice session
    ↓
11. Audio Capture → Data Storage: Finalize session metadata
    ↓
12. UX Layer → User: Optional reflection interface
    ↓
13. Data Storage: Session marked complete, ready for analysis
```

### 3.4 Post-Session Analysis Phase (Asynchronous)

```
14. Audio Processing: Multi-algorithm pitch detection
    ↓
15. Audio Processing → Feature Extraction: Pitch contours + confidence
    ↓
16. Feature Extraction: Musical feature computation
    ↓
17. Feature Extraction → Evaluation & Scoring: Musical characteristics
    ↓
18. Evaluation & Scoring: Multi-dimensional assessment
    ↓
19. Evaluation & Scoring → Feedback Engine: Scores + trends
    ↓
20. Feedback Engine: Generate narratives and recommendations
    ↓
21. All results → Data Storage: Persist analysis results
    ↓
22. Visualization Layer: Update charts and displays
    ↓
23. UX Layer: Feedback available for user review
```

### 3.5 User Feedback Review Phase

```
24. User accesses feedback (next session or on-demand)
    ↓
25. UX Layer → Visualization Layer: Request relevant displays
    ↓
26. Visualization Layer → Data Storage: Retrieve analysis results
    ↓
27. UX Layer: Present layered feedback (summary → detailed → technical)
    ↓
28. User reviews progress and recommendations
```

## 4. Module Boundaries & Interfaces

### 4.1 Interface Design Principles

**Clear Contracts**: Each interface defines explicit inputs, outputs, and error conditions
**Version Compatibility**: Interfaces include version information for evolution management
**Error Propagation**: Consistent error handling and confidence propagation
**Data Immutability**: Interfaces pass immutable data structures where possible
**Async Boundaries**: Clear separation between synchronous and asynchronous operations

### 4.2 Key Interface Definitions

**Audio Capture → Audio Processing**:
```python
interface AudioProcessingInput {
    audio_file_path: Path
    session_metadata: SessionMetadata
    quality_requirements: QualityThresholds
    sa_reference: Optional[Float]  # Hz
}

interface AudioProcessingOutput {
    pitch_contour: PitchContour
    confidence_scores: ConfidenceArray
    quality_assessment: QualityMetrics
    processing_metadata: ProcessingInfo
}
```

**Feature Extraction → Evaluation & Scoring**:
```python
interface EvaluationInput {
    musical_features: MusicalFeatures
    raga_context: RagaProfile
    historical_baseline: PersonalBaseline
    session_context: SessionContext
}

interface EvaluationOutput {
    dimensional_scores: DimensionalScores
    confidence_levels: ConfidenceMetrics
    trend_indicators: TrendAnalysis
    explanation_data: ExplanationTrace
}
```

**Evaluation & Scoring → Feedback Engine**:
```python
interface FeedbackInput {
    evaluation_results: EvaluationOutput
    historical_trends: TrendHistory
    user_preferences: FeedbackPreferences
    session_context: SessionContext
}

interface FeedbackOutput {
    daily_summary: DailySummary
    recommendations: PracticeRecommendations
    progress_narrative: ProgressStory
    explanations: ScoreExplanations
}
```

### 4.3 Error Handling Strategy

**Graceful Degradation**: System continues operation with reduced functionality when components fail
**Confidence Propagation**: Errors reduce confidence rather than causing complete failure
**User Communication**: Clear, non-technical error messages with suggested actions
**Recovery Mechanisms**: Automatic retry and fallback strategies where appropriate

### 4.4 Data Validation Boundaries

**Input Validation**: Each subsystem validates inputs and rejects invalid data
**Output Verification**: Results include self-consistency checks and sanity validation
**Cross-Validation**: Multiple subsystems cross-check critical results
**User Feedback Integration**: Validation errors communicated to users with guidance

## 5. Technology-Agnostic Design Decisions

### 5.1 Programming Language Considerations

**Backend Processing**: Python preferred for scientific computing ecosystem (librosa, scipy, numpy)
**Frontend Interface**: Technology-agnostic design supports multiple UI frameworks
**Database Layer**: SQL-based with ORM abstraction for portability
**Audio Processing**: Native library integration through standard interfaces

### 5.2 Storage Architecture

**Relational Database**: Metadata and structured data (SQLite for local-first operation)
**File System**: Audio files and large binary arrays (platform-agnostic paths)
**Cache Management**: Configurable storage backends for derived data
**Backup Strategy**: Standard file-based backup compatible with user tools

### 5.3 Concurrency Model

**Producer-Consumer**: Audio capture produces data for analysis consumption
**Pipeline Processing**: Analysis stages process data in pipeline fashion
**Background Processing**: Heavy computation occurs asynchronously
**UI Responsiveness**: User interface remains responsive during processing

### 5.4 Configuration Management

**User Preferences**: Stored in standard configuration files
**System Settings**: Environment-specific configuration with defaults
**Algorithm Parameters**: Versioned parameter sets for reproducibility
**Calibration Data**: User-specific calibration stored with session data

## 6. Component Synchronization Patterns

### 6.1 Synchronous Components

**User Interface Interactions**:
- Session start/stop commands
- Settings and preference changes
- Immediate feedback requests
- Navigation and display updates

**Real-time Audio Capture**:
- Recording control and monitoring
- Quality assessment during capture
- Session metadata collection
- File system operations

**Data Retrieval Operations**:
- Database queries for display
- Configuration and preference access
- Cache lookups for visualization
- Historical data retrieval

### 6.2 Asynchronous Components

**Audio Analysis Pipeline**:
- Pitch detection processing
- Feature extraction computation
- Musical analysis and scoring
- Trend analysis and pattern recognition

**Background Data Management**:
- Cache updates and maintenance
- Backup and archival operations
- Database optimization and cleanup
- File system organization

**Feedback Generation**:
- Narrative and recommendation synthesis
- Progress story compilation
- Explanation and traceability building
- Visualization data preparation

### 6.3 Batch-Based Components

**Session Analysis**:
- Complete session processing after recording
- Historical recomputation with algorithm updates
- Bulk data migration and format conversion
- Periodic consistency validation

**Trend Computation**:
- Daily, weekly, and monthly summary generation
- Long-term pattern analysis and plateau detection
- Comparative analysis across time periods
- Statistical validation and sanity checking

**Maintenance Operations**:
- Database optimization and indexing
- Cache cleanup and reorganization
- Backup verification and integrity checking
- Performance monitoring and optimization

## 7. Architectural Constraints Compliance

### 7.1 Offline-First Requirements

**No Network Dependencies**: All core functionality operates without internet connection
**Local Data Storage**: Complete data sovereignty with user-controlled storage
**Embedded Algorithms**: All analysis algorithms included in application distribution
**Self-Contained Operation**: No external services required for any functionality

### 7.2 Privacy Preservation

**Local Processing**: All analysis performed on user's device
**No Telemetry**: No usage tracking or analytics data collection
**User Data Control**: Complete user ownership of all practice data
**Optional Sharing**: Export capabilities under explicit user control

### 7.3 Long-Term Reliability

**Data Format Stability**: Open, documented formats for long-term accessibility
**Algorithm Versioning**: Backward compatibility and migration strategies
**Hardware Independence**: Platform-agnostic design for device longevity
**Graceful Evolution**: Architecture supports decades of enhancement

### 7.4 Recomputation Support

**Immutable Source Data**: Original audio recordings never modified
**Versioned Analysis**: Multiple analysis versions can coexist
**Incremental Processing**: Selective recomputation of affected data
**Historical Preservation**: Original analysis results preserved during updates

## 8. Future Extensibility Considerations

### 8.1 Plugin Architecture Readiness

**Component Interfaces**: Well-defined boundaries enable plugin development
**Algorithm Swapping**: Analysis components designed for easy replacement
**Feature Extension**: New musical features can be added without core changes
**UI Customization**: Interface components support theming and customization

### 8.2 Multi-User Preparation

**Data Isolation**: Architecture naturally supports user-specific data partitioning
**Shared Resources**: Common components (raga knowledge, algorithms) easily shared
**Permission Framework**: Foundation for access control and privacy management
**Scalability Considerations**: Design patterns support multiple concurrent users

### 8.3 Advanced Analytics Integration

**Machine Learning Readiness**: Feature extraction provides ML-ready data formats
**Research Collaboration**: Data model supports academic research integration
**Teacher Dashboard**: Architecture enables instructor oversight capabilities
**Comparative Analysis**: Framework supports cross-user analysis for teaching

## 9. Implementation Priorities

### Phase 1: Core Foundation (Months 1-3)
1. **Data Storage Subsystem**: Database schema and file organization
2. **Audio Capture Subsystem**: Basic recording and session management
3. **Audio Processing Subsystem**: Single-algorithm pitch detection
4. **Basic UX Layer**: Session initiation and simple feedback display

### Phase 2: Analysis Pipeline (Months 4-6)
1. **Feature Extraction Subsystem**: Musical feature computation
2. **Multi-algorithm Audio Processing**: Consensus and confidence mechanisms
3. **Basic Evaluation & Scoring**: Simple dimensional assessment
4. **Visualization Layer**: Pitch contours and basic progress charts

### Phase 3: Intelligence Layer (Months 7-9)
1. **Advanced Evaluation & Scoring**: Raga-specific and trend analysis
2. **Feedback Engine Subsystem**: Narrative generation and recommendations
3. **Enhanced Visualization**: Comprehensive progress and comparison displays
4. **Advanced UX Features**: Layered information and reflection interfaces

### Phase 4: Refinement & Extension (Months 10-12)
1. **Performance Optimization**: Efficient processing and caching
2. **Advanced Analytics**: Plateau detection and breakthrough identification
3. **Extensibility Framework**: Plugin architecture and customization
4. **Validation and Testing**: Comprehensive quality assurance

## 10. Success Criteria

### 10.1 Architectural Quality Metrics

**Modularity**: Each subsystem can be developed and tested independently
**Replaceability**: Components can be swapped without affecting other subsystems
**Testability**: Comprehensive unit and integration testing coverage
**Performance**: Real-time audio capture with batch analysis completion <5 minutes
**Reliability**: System operates consistently across different hardware configurations

### 10.2 Musical Authenticity Validation

**Expert Review**: Traditional practitioners validate musical correctness
**User Studies**: Practitioners report meaningful improvement correlation
**Teacher Integration**: System data supports rather than conflicts with instruction
**Cultural Sensitivity**: Respectful integration with traditional learning approaches

### 10.3 Long-Term Sustainability

**Data Longevity**: User data remains accessible across system updates
**Algorithm Evolution**: New analysis methods integrate without breaking changes
**Hardware Independence**: System operates across different computing platforms
**User Autonomy**: Complete user control over data and system behavior

This architecture provides a robust foundation for the Riyaz Tracker system, balancing analytical sophistication with practical implementation constraints while maintaining the flexibility needed for long-term musical development tracking.