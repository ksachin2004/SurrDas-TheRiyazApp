"""
Feedback & Intelligence Layer.

This layer is responsible for:
- Feedback generation from scores and musical interpretations
- Context-aware practice recommendations
- Progress tracking and trend analysis
- Musically appropriate explanation generation

Layer Boundaries:
- OWNS: Human-readable feedback, practice recommendations, contextual guidance
- MUST NEVER: Compute scores directly, modify musical interpretations, access raw audio
- PROVIDES: Human-readable feedback with explanations and confidence qualifiers

All feedback must be culturally appropriate, musically informed, and
provide clear explanations for assessments and recommendations.
"""