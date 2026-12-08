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


## Day 4 – LLM Integration and Evaluation

### Objective
Integrate Gemini using LangChain, generate structured network configuration risk assessments, and evaluate the LLM against the labeled synthetic dataset.

### Work completed

**1. Gemini integration**
- Set up Gemini API access using Google AI Studio.
- Installed `langchain-google-genai` and `python-dotenv`.
- Configured API key through `.env` and ensured secrets are excluded using `.gitignore`.
- Integrated Gemini Flash Lite through LangChain.

**2. LLM reviewer**
- Created `src/risk_reviewer/llm_reviewer.py`.
- Built a reusable LangChain prompt using system and human messages.
- Added network configuration risk assessment instructions.
- Integrated Pydantic structured output using `ReviewResult`.
- Implemented `review_with_llm()` to accept a `ConfigDiff` and return a structured review.

**3. Evidence-based prompting**
- Added strict evidence requirements: cite exact configuration lines and never invent findings.
- Added uncertainty handling: do not assume a security control is absent merely because it is not shown in the diff.
- Added category definitions to improve classification consistency.

**4. Dataset refinement**
- Revisited NET-009.
- Changed expected risk from `high` to `medium`.
- Changed expected action from `block` to `review`.
- Retained only `routing_protocol_change` as the expected category.
- Reason: the supplied diff identifies a new eBGP peer but does not establish whether route-filtering policies are configured elsewhere.

**5. LLM evaluation**
- Extended `evaluation.py` with LLM prediction generation.
- Created `scripts/evaluate_llm.py` to evaluate selected examples and holdout examples.
- Fixed category evaluation to include predicted-only categories.
- Created `scripts/inspect_llm_errors.py` to inspect incorrect predictions.

### Evaluation results

**Development examples (3 samples)**

| Metric | Result |
|---|---:|
| Action accuracy | 100% |
| Category micro F1 | 100% |

**Holdout examples (17 samples)**

| Metric | Result |
|---|---:|
| Action accuracy | 58.82% |
| Action macro F1 | 59.83% |
| Category micro F1 | 70.27% |
| Category macro F1 | 65.45% |

Note: The 17-example holdout was subsequently inspected for error analysis. It is no longer an untouched holdout for future prompt tuning.

### Error analysis

Identified the following areas for improvement:

- Underestimation of high-risk changes, particularly prefix-list removal, AAA fallback removal and STP priority changes.
- Inconsistent category classification, especially management-plane exposure and authentication changes.
- False positives for benign changes such as prefix-list renumbering and banner wording updates.
- Underestimation of operational impact for NTP, OSPF, trunk VLAN and MTU changes.

### Testing

- Added `tests/test_llm_reviewer.py`.
- Resolved a pytest module-name collision between `scripts/` and `tests/`.
- Full test suite: **34 passed**.
- 17 dependency deprecation warnings from LangSmith; no test failures.

### Key learnings

- LangChain provides a common interface for interacting with LLM providers.
- Pydantic structured output enforces the expected response schema but does not guarantee correct risk reasoning.
- Prompt quality and ground-truth quality both influence evaluation results.
- Accuracy on development examples does not establish generalisation.
- Evidence-based assessment is essential when reviewing network configuration changes.

### Pending work

- Connect the shared risk policy to the LLM reviewer and deterministic rule engine.
- Improve severity assessment and category consistency.
- Add read-only network context tools.
- Introduce LangGraph orchestration, verification and human approval.

### Day 4 outcome

Successfully integrated Gemini into the Config Risk Reviewer and established an initial LLM evaluation workflow. The reviewer produces structured results, but further work is required to improve risk classification and operational reasoning.