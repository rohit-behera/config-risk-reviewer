## Day 2 – Rule-based reviewer

### Completed
- Implemented configuration risk detectors.
- Added risk severity to Finding schema.
- Implemented risk aggregation.
- Implemented APPROVE / REVIEW / BLOCK decisions.
- Added review_config() as the main entry point.
- Added unit and integration tests.

### Test results
- 28 tests passed.

### Key learnings
- Separation of detection and decision-making.
- Pydantic schema validation.
- Unit testing and integration testing.
- Risk aggregation using severity priority.

### Limitations
- Rule-based detection is heuristic and may miss contextual risks.
- Some detectors have limited test coverage.
- Synthetic dataset labels require evaluation.

### Next
- Day 3: Build the evaluation framework.


## Day 3 — Evaluation Framework

### Completed
- Dataset loader
- Rule-based prediction generation
- Action classification metrics
- Confusion matrix
- Category-level evaluation
- Baseline report saved

### Baseline results
- Samples: 20
- Action accuracy: 85%
- Action macro F1: 0.844

### Failure analysis
- NET-009: Expected block, predicted review
- NET-015: Expected approve, predicted review
- NET-017: Expected approve, predicted review

### Limitations
- Dataset contains only 20 synthetic examples.
- Labels are manually assigned and may be context-dependent.
- Results do not represent real-world network configuration performance.

### Next
- Integrate Gemini using LangChain.
- Evaluate LLM predictions against the same dataset.