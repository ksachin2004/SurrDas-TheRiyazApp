"""
Musical Interpretation Layer.

This layer is responsible for:
- Swara mapping and frequency-to-note conversion
- Raga constraint application and validation
- Ornament detection and characterization
- Rhythm analysis and beat tracking

Layer Boundaries:
- OWNS: Musical annotations, cultural context, rule-based interpretation
- MUST NEVER: Generate scores or feedback, make practice recommendations, store raw audio
- PROVIDES: Musical annotations with cultural context and confidence levels

All components in this layer must be rule-based and explainable,
providing clear reasoning for musical interpretations.
"""