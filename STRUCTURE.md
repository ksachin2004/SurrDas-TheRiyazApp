# Complete Directory Structure

## Offline Riyaz Intelligence System - Full Modular Architecture

This document provides a complete, detailed view of the entire directory structure.

---

## Root Level

```
offline-riyaz-intelligence/
├── README.md                 # Main project documentation
├── LICENSE                   # Project license
├── .gitignore               # Git ignore patterns
├── .env.example             # Environment variables template
├── pyproject.toml           # Python project configuration (Poetry/setuptools)
├── requirements.txt         # Python dependencies
├── package.json             # Node.js/Electron dependencies
├── electron-builder.yml     # Electron build configuration
├── STRUCTURE.md             # This file
└── DIRECTORY_STRUCTURE.txt  # Auto-generated directory listing
```

---

## Documentation Layer (`docs/`)

### Architecture Documentation
```
docs/architecture/
├── overview/
│   ├── system_mental_model.md      # High-level system understanding
│   ├── layer_interaction.md        # How layers communicate
│   └── runtime_flow.md             # Application execution flow
├── layers/
│   ├── audio_layer.md              # Audio capture and processing
│   ├── analysis_layer.md           # Musical analysis engine
│   ├── data_layer.md               # Storage and persistence
│   └── experience_layer.md         # User interface design
└── cross_cutting/
    ├── background_workers.md       # Async processing architecture
    ├── calibration_engine.md       # Sa calibration system
    └── reliability_safeguards.md   # Error handling and validation
```

### Audio Documentation
```
docs/audio/
├── capture/                        # Recording system design
├── preprocessing/                  # Audio cleaning pipeline
├── pitch_detection/                # Pitch extraction algorithms
└── smoothing/                      # Pitch curve smoothing
```

### Analysis Documentation
```
docs/analysis/
├── pitch_metrics/                  # Pitch accuracy and stability
├── akar/                          # Akar (sustained note) analysis
├── alankar/                       # Alankar (pattern) analysis
├── raga_intelligence/             # Raga-specific analysis
├── trend_analysis/                # Long-term progress tracking
└── vocal_health/                  # Voice health monitoring
```

### Database Documentation
```
docs/database/
├── schema/                        # Database schema design
├── migrations/                    # Migration strategy
└── versioning/                    # Version management
```

### UX Documentation
```
docs/ux/
├── dashboards/                    # Dashboard design
├── calendar/                      # Calendar view design
├── comparison/                    # Comparison view design
└── feedback_logic/                # Feedback presentation rules
```

### Calibration Documentation
```
docs/calibration/
├── sa_calibration/                # Sa (reference pitch) calibration
├── mic_calibration/               # Microphone calibration
└── noise_profiles/                # Noise profiling and reduction
```

---

## Scripts Layer (`scripts/`)

### Environment Scripts
```
scripts/environment/
├── init_environment.py            # Initialize development environment
├── validate_dependencies.py       # Verify all dependencies installed
└── verify_versions.py             # Check version compatibility
```

### Audio Scripts
```
scripts/audio/
├── test_microphone.py             # Test audio input device
├── record_sample.py               # Record test sample
└── profile_noise.py               # Create noise profile
```

### Database Scripts
```
scripts/database/
├── init_db.py                     # Initialize database
├── migrate_db.py                  # Run migrations
└── validate_schema.py             # Verify schema integrity
```

### Analysis Scripts
```
scripts/analysis/
├── recompute_all.py               # Recompute all sessions
├── recompute_session.py           # Recompute single session
└── benchmark_algorithms.py        # Benchmark pitch algorithms
```

### Backup Scripts
```
scripts/backup/
├── export_backup.py               # Create exportable backup
├── import_backup.py               # Restore from backup
└── verify_backup.py               # Verify backup integrity
```

---

## Data Layer (`data/`)

### Database Storage
```
data/database/
├── sqlite/
│   ├── riyaz.db                   # Main SQLite database
│   └── metadata.json              # Database metadata
├── schema_versions/
│   ├── v1/                        # Schema version 1
│   ├── v2/                        # Schema version 2
│   └── v3/                        # Schema version 3
└── migrations/
    ├── 001_initial.sql            # Initial schema
    ├── 002_analysis_version.sql   # Add analysis versioning
    └── 003_health_metrics.sql     # Add health metrics
```

### Audio Storage
```
data/audio/
├── raw/                           # Immutable raw recordings
│   └── YYYY/MM/DD/               # Date-based organization
├── cleaned/                       # Preprocessed audio
│   └── YYYY/MM/DD/
└── metadata/
    └── session_metadata.json      # Session metadata
```

### Spectrograms
```
data/spectrograms/
├── raw/                           # Raw spectrograms
├── cleaned/                       # Cleaned spectrograms
├── pitch_overlay/                 # Spectrograms with pitch overlay
└── comparison/                    # Comparison spectrograms
```

### Cache Storage
```
data/cache/
├── pitch_curves/                  # Extracted pitch curves
├── smoothed_pitch/                # Smoothed pitch data
├── feature_vectors/               # Computed features
├── raga_scores/                   # Raga analysis results
└── daily_summaries/               # Daily aggregated data
```

### ML Models
```
data/models/
├── clustering/                    # Session clustering models
├── regression/                    # Trend prediction models
├── prediction/                    # Quality prediction models
└── voice_signature/               # Voice signature models
```

### Calibration Data
```
data/calibration/
├── sa_profiles/                   # Sa calibration profiles
├── mic_profiles/                  # Microphone profiles
└── noise_profiles/                # Noise reduction profiles
```

### Backups
```
data/backups/
├── full/                          # Full system backups
├── incremental/                   # Incremental backups
└── exports/                       # Exportable archives
```

---

## Backend Layer (`backend/`)

### Core Application
```
backend/app/
├── main.py                        # FastAPI application entry point
├── __init__.py
└── core/
    ├── __init__.py
    ├── config/                    # Configuration management
    ├── logging/                   # Logging setup
    ├── constants/                 # Application constants
    └── lifecycle/                 # App startup/shutdown
```

### API Layer
```
backend/app/api/
├── __init__.py
├── router/                        # Main API router
├── sessions/                      # Session management endpoints
├── recordings/                    # Recording endpoints
├── analysis/                      # Analysis endpoints
├── calibration/                   # Calibration endpoints
├── trends/                        # Trend analysis endpoints
└── health/                        # Health analytics endpoints
```

### Audio Processing
```
backend/app/audio/
├── __init__.py
├── capture/
│   ├── __init__.py
│   ├── stream/                    # Audio streaming
│   ├── buffering/                 # Buffer management
│   └── writers/                   # WAV file writers
├── preprocessing/
│   ├── __init__.py
│   ├── silence_trimming/          # Silence detection and removal
│   ├── noise_reduction/           # Noise reduction algorithms
│   ├── normalization/             # Loudness normalization
│   └── smoothing/                 # Audio smoothing
└── utils/                         # Audio utility functions
```

### Pitch Detection
```
backend/app/pitch/
├── __init__.py
├── detectors/
│   ├── __init__.py
│   ├── yin/                       # YIN algorithm
│   ├── pyin/                      # PYIN algorithm
│   └── autocorrelation/           # Autocorrelation method
├── consensus/                     # Multi-algorithm consensus
├── calibration/                   # Sa calibration
└── conversion/                    # Frequency to swara conversion
```

### Musical Analysis
```
backend/app/analysis/
├── __init__.py
├── pitch_metrics/                 # Pitch accuracy metrics
├── stability/                     # Pitch stability analysis
├── drift/                         # Pitch drift detection
├── transitions/                   # Swara transition analysis
├── akar/                          # Akar analysis
├── alankar/                       # Alankar analysis
└── raga/
    ├── __init__.py
    ├── rules/                     # Raga grammar rules
    ├── scoring/                   # Raga purity scoring
    └── phrases/                   # Phrase analysis
```

### Intelligence Layer
```
backend/app/intelligence/
├── __init__.py
├── trends/                        # Trend analysis
├── plateau_detection/             # Plateau identification
├── clustering/                    # Session clustering
├── prediction/                    # Quality prediction
└── personalization/               # User-specific insights
```

### Health Analytics
```
backend/app/health/
├── __init__.py
├── range/                         # Vocal range tracking
├── fatigue/                       # Fatigue detection
├── correlations/                  # Multi-factor correlations
└── alerts/                        # Health alerts
```

### Database Layer
```
backend/app/database/
├── __init__.py
├── connection/                    # Database connection management
├── models/                        # SQLAlchemy models
├── repositories/                  # Data access layer
├── migrations/                    # Migration management
└── versioning/                    # Schema versioning
```

### Background Workers
```
backend/app/workers/
├── __init__.py
├── scheduler/                     # Task scheduling
├── task_queue/                    # Queue management
├── analysis_jobs/                 # Analysis job processing
└── recomputation/                 # Recomputation engine
```

### Validation Layer
```
backend/app/validation/
├── __init__.py
├── audio_validation/              # Audio quality validation
├── pitch_validation/              # Pitch data validation
└── data_validation/               # General data validation
```

### Utilities
```
backend/app/utils/
├── __init__.py
├── filesystem/                    # File system operations
├── math/                          # Mathematical utilities
├── time/                          # Time and date utilities
└── decorators/                    # Custom decorators
```

### Raga Library
```
backend/raga_library/
├── yaman/
│   └── definition.json            # Yaman raga definition
├── bhairav/
│   └── definition.json            # Bhairav raga definition
├── todi/
│   └── definition.json            # Todi raga definition
└── bhimpalasi/
    └── definition.json            # Bhimpalasi raga definition
```

---

## Frontend Layer (`frontend/`)

### Electron Main Process
```
frontend/electron/
├── main/
│   └── index.js                   # Main process entry point
├── preload/
│   └── index.js                   # Preload scripts
├── ipc/
│   └── handlers.js                # IPC handlers
└── lifecycle/
    └── app.js                     # App lifecycle management
```

### React Application
```
frontend/src/
├── index.tsx                      # React entry point
├── App.tsx                        # Root component
└── app/                           # App configuration
```

### API Client Layer
```
frontend/src/api/
├── sessions/
│   └── index.ts                   # Session API client
├── analysis/
│   └── index.ts                   # Analysis API client
├── trends/
│   └── index.ts                   # Trends API client
└── health/
    └── index.ts                   # Health API client
```

### Feature Modules
```
frontend/src/features/
├── dashboard/
│   └── Dashboard.tsx              # Main dashboard
├── calendar/
│   └── Calendar.tsx               # Calendar view
├── session_detail/
│   └── SessionDetail.tsx          # Session detail view
├── comparison/
│   └── Comparison.tsx             # Comparison view
├── calibration/
│   └── Calibration.tsx            # Calibration interface
└── settings/
    └── Settings.tsx               # Settings page
```

### Reusable Components
```
frontend/src/components/
├── charts/                        # Chart components
├── audio/                         # Audio player components
├── visualizations/                # Data visualization components
└── common/                        # Common UI components
```

### State Management
```
frontend/src/state/
├── store/
│   └── index.ts                   # Redux store configuration
├── sessions/
│   └── slice.ts                   # Sessions state slice
├── analysis/
│   └── slice.ts                   # Analysis state slice
└── ui/
    └── slice.ts                   # UI state slice
```

### Custom Hooks
```
frontend/src/hooks/
├── audio/
│   └── useAudio.ts                # Audio playback hook
├── pitch/
│   └── usePitch.ts                # Pitch visualization hook
└── trends/
    └── useTrends.ts               # Trends data hook
```

### Styling
```
frontend/src/styles/
├── themes/
│   └── theme.ts                   # Theme configuration
├── layouts/
│   └── global.css                 # Global styles
└── charts/
    └── charts.css                 # Chart-specific styles
```

### Utilities
```
frontend/src/utils/
├── formatting/
│   └── index.ts                   # Formatting utilities
├── math/
│   └── index.ts                   # Math utilities
└── dates/
    └── index.ts                   # Date utilities
```

### Public Assets
```
frontend/public/
├── index.html                     # HTML template
└── assets/                        # Static assets (images, icons)
```

---

## Test Layer (`tests/`)

### Audio Tests
```
tests/audio/
├── __init__.py
├── capture/                       # Audio capture tests
├── preprocessing/                 # Preprocessing tests
└── smoothing/                     # Smoothing tests
```

### Pitch Tests
```
tests/pitch/
├── __init__.py
├── detectors/                     # Pitch detector tests
├── consensus/                     # Consensus algorithm tests
└── calibration/                   # Calibration tests
```

### Analysis Tests
```
tests/analysis/
├── __init__.py
├── pitch_metrics/                 # Pitch metrics tests
├── akar/                          # Akar analysis tests
├── alankar/                       # Alankar analysis tests
└── raga/                          # Raga intelligence tests
```

### Intelligence Tests
```
tests/intelligence/
├── __init__.py
├── trends/                        # Trend analysis tests
├── clustering/                    # Clustering tests
└── prediction/                    # Prediction tests
```

### Database Tests
```
tests/database/
├── __init__.py
├── migrations/                    # Migration tests
└── repositories/                  # Repository tests
```

### Integration Tests
```
tests/integration/
├── __init__.py
├── full_session_flow/             # End-to-end session tests
├── recomputation_pipeline/        # Recomputation tests
└── offline_guarantees/            # Offline functionality tests
```

---

## Total Structure Summary

### Directory Count by Layer

- **Documentation**: 23 directories
- **Scripts**: 5 directories
- **Data**: 27 directories
- **Backend**: 60+ directories
- **Frontend**: 30+ directories
- **Tests**: 18 directories

### File Types

- **Python Files**: 100+ `__init__.py` and module files
- **TypeScript/JavaScript**: 30+ React and Electron files
- **Configuration**: 8 root-level config files
- **Documentation**: 30+ markdown files
- **SQL**: 3 migration files
- **JSON**: 4+ raga definition files

---

## Key Design Principles

1. **Modularity**: Each folder has a single, clear purpose
2. **Scalability**: Easy to add new ragas, algorithms, or features
3. **Testability**: Mirror structure in tests for easy validation
4. **Maintainability**: Clear separation of concerns
5. **Recomputability**: Immutable data with versioned analysis
6. **Offline-First**: No external dependencies in core functionality

---

## Next Steps

1. **Populate Documentation**: Fill in all `.md` files with detailed specs
2. **Implement Core Modules**: Start with audio capture and pitch detection
3. **Build Database Schema**: Create initial migration
4. **Develop API Endpoints**: Implement FastAPI routes
5. **Create UI Components**: Build React components
6. **Write Tests**: Comprehensive test coverage
7. **Add Raga Definitions**: Populate raga library
8. **Calibration Wizard**: Build Sa calibration interface

---

**This structure is production-ready and designed for long-term evolution.**
