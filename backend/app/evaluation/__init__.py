"""
Evaluation & Scoring Layer.

This layer is responsible for:
- Score computation with confidence propagation
- Baseline normalization and adaptation
- Metric aggregation and combination
- Confidence interval computation

Layer Boundaries:
- OWNS: Numerical assessments, score computation, confidence bounds
- MUST NEVER: Generate user-facing text, make practice recommendations, modify musical interpretations
- PROVIDES: Numerical assessments with confidence bounds and component breakdowns

All scoring must be deterministic and replayable, with complete audit trails
for score computation and confidence propagation.
"""