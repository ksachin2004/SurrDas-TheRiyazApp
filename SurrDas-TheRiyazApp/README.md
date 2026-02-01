# Offline Riyaz Intelligence System

> A local-first, privacy-preserving, guru-aligned analytical companion for Indian classical music practice

## Overview

The **Offline Riyaz Intelligence System** transforms daily riyaz from subjective feeling into measurable musical intelligence. This system provides objective, structured, long-term feedback for Indian classical music practitioners while respecting the sacred relationship between student and guru.

### Key Features

- **100% Offline** - No internet dependency, complete data ownership
- **Indian Classical First** - Sa-relative pitch, raga-aware analysis
- **Long-term Intelligence** - Track progress over months and years
- **Privacy Preserving** - All data stays on your machine
- **Guru-Aligned** - Supports, never replaces, your teacher
- **Recomputable** - All analysis can be regenerated years later

---

## Project Structure

```
offline-riyaz-intelligence/
│
├── Root Configuration Files
│   ├── README.md              # This file
│   ├── LICENSE                # Project license
│   ├── .gitignore            # Git ignore patterns
│   ├── .env.example          # Environment variables template
│   ├── pyproject.toml        # Python project configuration
│   ├── requirements.txt      # Python dependencies
│   ├── package.json          # Node.js dependencies
│   └── electron-builder.yml  # Electron build configuration
│
├── docs/                  # Comprehensive documentation
│   ├── architecture/         # System design and architecture
│   ├── audio/               # Audio processing documentation
│   ├── analysis/            # Analysis algorithms documentation
│   ├── database/            # Database schema and versioning
│   ├── ux/                  # User experience design
│   └── calibration/         # Calibration procedures
│
├── scripts/              # Developer and maintenance tools
│   ├── environment/         # Environment setup and validation
│   ├── audio/              # Audio testing and profiling
│   ├── database/           # Database initialization and migration
│   ├── analysis/           # Analysis recomputation and benchmarking
│   └── backup/             # Backup and restore utilities
│
├── data/                 # Data layer (configurable root)
│   ├── database/           # SQLite database and migrations
│   ├── audio/              # Raw and processed audio files
│   ├── spectrograms/       # Visual representations
│   ├── cache/              # Computed features and summaries
│   ├── models/             # ML models (optional)
│   ├── calibration/        # Calibration profiles
│   └── backups/            # Backup archives
│
├── backend/             # Python + FastAPI backend
│   ├── app/                # Main application code
│   │   ├── core/           # Core configuration and lifecycle
│   │   ├── api/            # REST API endpoints
│   │   ├── audio/          # Audio capture and preprocessing
│   │   ├── pitch/          # Pitch detection algorithms
│   │   ├── analysis/       # Musical analysis engines
│   │   ├── intelligence/   # Trend and prediction systems
│   │   ├── health/         # Vocal health analytics
│   │   ├── database/       # Database layer
│   │   ├── workers/        # Background processing
│   │   ├── validation/     # Data validation
│   │   └── utils/          # Utility functions
│   └── raga_library/       # Raga definitions and rules
│
├── frontend/            # Electron + React frontend
│   ├── electron/           # Electron main process
│   ├── src/                # React application
│   │   ├── api/            # API client layer
│   │   ├── features/       # Feature modules
│   │   ├── components/     # Reusable components
│   │   ├── state/          # State management
│   │   ├── hooks/          # Custom React hooks
│   │   ├── styles/         # Styling and themes
│   │   └── utils/          # Utility functions
│   └── public/             # Static assets
│
└── tests/               # Comprehensive test suite
    ├── audio/              # Audio processing tests
    ├── pitch/              # Pitch detection tests
    ├── analysis/           # Analysis algorithm tests
    ├── intelligence/       # Intelligence system tests
    ├── database/           # Database tests
    └── integration/        # End-to-end integration tests
```

---

## Architecture Overview

### Four Vertical Layers

1. **Audio Layer** - High-fidelity capture and preprocessing
2. **Data Layer** - Immutable storage with versioning
3. **Analysis Layer** - Musical intelligence extraction
4. **Experience Layer** - Respectful, insightful UI

### Two Cross-Cutting Services

1. **Background Workers** - Asynchronous analysis pipeline
2. **Calibration Engine** - Sa calibration and reliability safeguards

---

## Core Capabilities

### Audio Processing
- **Capture**: 44.1kHz, 16-bit PCM WAV recording
- **Preprocessing**: Silence trimming, noise reduction, normalization
- **Pitch Detection**: Multi-algorithm consensus (YIN, PYIN, Autocorrelation)
- **Sa Calibration**: Manual or automatic reference pitch detection

### Musical Analysis
- **Pitch Metrics**: Stability, drift, deviation, transitions
- **Akar Analysis**: Endurance, breath control, sustain quality
- **Alankar Analysis**: Pattern consistency, swara clarity
- **Raga Intelligence**: Grammar compliance, phrase analysis, purity scoring

### Long-term Intelligence
- **Trend Analysis**: Progress tracking over time
- **Plateau Detection**: Identify stagnation periods
- **Vocal Health**: Range monitoring, fatigue detection
- **Personalization**: Voice signature and clustering

### Data Management
- **Immutable Storage**: Raw audio never modified
- **Versioned Analysis**: Recompute with improved algorithms
- **Backup System**: Full and incremental backups
- **Export/Import**: Portable data format

---

## Getting Started

### Prerequisites

- Python 3.9+
- Node.js 16+
- Audio input device (microphone)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd offline-riyaz-intelligence

# Install Python dependencies
pip install -r requirements.txt

# Install Node.js dependencies
npm install

# Initialize the database
python scripts/database/init_db.py

# Verify audio hardware
python scripts/audio/test_microphone.py
```

### Running the Application

```bash
# Start the backend server
cd backend
uvicorn app.main:app --reload

# Start the frontend (in a new terminal)
cd frontend
npm run dev
```

---

## Documentation

Detailed documentation is available in the `docs/` directory:

- **Architecture**: System design and layer breakdown
- **Audio**: Recording, preprocessing, and pitch detection
- **Analysis**: Metrics, algorithms, and raga intelligence
- **Database**: Schema, migrations, and versioning
- **UX**: Dashboard, calendar, and comparison views
- **Calibration**: Sa calibration and reliability safeguards

---

## Testing

```bash
# Run all tests
pytest tests/

# Run specific test categories
pytest tests/audio/
pytest tests/pitch/
pytest tests/analysis/
pytest tests/integration/
```

---

## Maintenance Scripts

### Environment
- `scripts/environment/init_environment.py` - Initialize development environment
- `scripts/environment/validate_dependencies.py` - Verify all dependencies

### Audio
- `scripts/audio/test_microphone.py` - Test audio input device
- `scripts/audio/profile_noise.py` - Create noise profile for reduction

### Database
- `scripts/database/migrate_db.py` - Run database migrations
- `scripts/database/validate_schema.py` - Verify database integrity

### Analysis
- `scripts/analysis/recompute_all.py` - Recompute all analysis metrics
- `scripts/analysis/benchmark_algorithms.py` - Benchmark pitch detection

### Backup
- `scripts/backup/export_backup.py` - Create exportable backup
- `scripts/backup/import_backup.py` - Restore from backup

---

## Raga Library

The system includes definitions for common ragas:

- **Yaman** - Evening raga, Kalyan thaat
- **Bhairav** - Morning raga, Bhairav thaat
- **Todi** - Morning raga, Todi thaat
- **Bhimpalasi** - Afternoon raga, Kafi thaat

Each raga definition includes:
- Allowed swaras (notes)
- Vadi and Samvadi (dominant notes)
- Characteristic phrases (pakad)
- Forbidden note combinations

---

## Privacy & Data Ownership

- **100% Local**: All data stored on your machine
- **No Cloud**: No external servers or services
- **No Telemetry**: No usage tracking or analytics
- **Full Control**: Export, backup, or delete anytime

---

## Contributing

This project is designed for serious practitioners of Indian classical music. Contributions that enhance accuracy, respect musical tradition, and maintain offline-first principles are welcome.

---

## License

See `LICENSE` file for details.

---

## Acknowledgments

This system is built with deep respect for:
- The guru-shishya parampara
- The complexity of Indian classical music
- The privacy of artistic practice
- The importance of long-term dedication

---

## Support

For issues, questions, or suggestions, please refer to the documentation in the `docs/` directory or create an issue in the repository.

---

**Remember**: This system is a tool for self-awareness, not a replacement for your guru. Use it to enhance your practice, track your progress, and deepen your understanding of your own voice.

Happy Riyaz!
