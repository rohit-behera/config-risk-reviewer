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