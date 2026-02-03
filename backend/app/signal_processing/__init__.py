"""
Signal Processing & Feature Extraction Layer.

This layer is responsible for:
- Pitch detection using multiple algorithms
- Onset detection and temporal analysis
- Spectral analysis and time-frequency representations
- Noise profiling and quality assessment

Layer Boundaries:
- OWNS: Numerical feature extraction, algorithm implementations, confidence assessment
- MUST NEVER: Make musical judgments, apply raga-specific logic, generate user feedback
- PROVIDES: Numerical features with confidence intervals and processing metadata

All components in this layer must be stateless or manage state explicitly,
and must provide confidence intervals for all extracted features.
"""