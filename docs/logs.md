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



## Day 5 — Read-only Network Context Tools

### Completed
- Created `data/network_state.json` with synthetic network state for R1, R2, and SW2.
- Implemented four read-only context lookup functions in `src/risk_reviewer/network_context.py`:
  - `get_bgp_neighbor()`
  - `check_prefix_list_reference()`
  - `get_interface_config()`
  - `get_aaa_config()`
- Added tests for successful lookups, missing devices, missing configuration, and empty results.
- Added a test verifying that the tools do not modify the network snapshot.

### Test Results
- Network context tests: 13 passed.
- Full test suite: 47 passed.
- 17 LangSmith dependency deprecation warnings (non-blocking).

### Key Learnings
- Configuration diffs alone may not provide enough information to assess risk.
- Read-only Python tools can retrieve additional network context.
- Tool functions return evidence; they do not independently make risk decisions.
- The network snapshot contains synthetic data, not live device configurations.

## Day 6 – Agentic AI: Tool-Using Network Reviewer

### Objective
Convert the LLM reviewer into a tool-using agent that can independently
select read-only network context tools, investigate configuration
changes, and provide risk assessments.

### Implementation

1. Created a LangChain agent using `create_agent`.
2. Exposed four read-only network tools:
   - `check_prefix_list_reference_tool`
   - `get_bgp_neighbor_tool`
   - `get_interface_config_tool`
   - `get_aaa_config_tool`
3. Enabled the agent to select relevant tools based on the
   configuration diff.
4. Implemented a maximum tool-call limit of 5 using
   `ToolCallLimitMiddleware`.
5. Added handling for tool-call exhaustion. Incomplete assessments
   return an `incomplete` status instead of being presented as
   completed reviews.
6. Restricted the agent to approved read-only tools.
7. Updated agent instructions to enforce the project's risk policy,
   evidence requirements, and safety boundaries.

### Agent Evaluation

Tested the agent against representative scenarios:

| Scenario | Tool selected | Expected risk/action |
|---|---|---|
| Prefix-list removal with confirmed BGP dependency | Prefix-list reference lookup | MEDIUM / REVIEW |
| AAA local authentication fallback removal | AAA configuration lookup | HIGH / BLOCK |
| Cosmetic interface description change | No tool required | LOW / APPROVE |
| Prefix-list removal with limited lookup coverage | Prefix-list reference lookup | MEDIUM / REVIEW |

The agent was also tested for tool-call exhaustion and incomplete assessment handling.

### Evidence and Tool Safety

- Distinguished successful negative lookups from failed lookups.
- Added explicit handling for missing AAA configuration.
- Clarified that `referenced=false` only establishes that no BGP neighbor references were found; it does not establish that the prefix-list is unused elsewhere.
- Verified that incomplete network context is not treated as proof of safety.
- Preserved the read-only tool boundary.

### Evaluation Findings

Compared the deterministic rule engine and standalone LLM reviewer on a 17-example synthetic holdout.

The rule engine performed better on this particular dataset. The LLM showed variable results across runs, particularly in risk and action classification.

These results are specific to the small synthetic dataset and should not be interpreted as real-world accuracy.

### Tests

- Full pytest suite: **51 passed**.
- Tool wrapper tests: 4 passed.
- Tool-call limit enforcement: verified.
- Review wrapper incomplete-status handling: verified.
- Representative agent scenarios: manually verified.

17 non-blocking LangSmith dependency deprecation warnings.

### Key Learning

The deterministic rule engine and LLM reviewer have complementary roles. The rule engine provides consistent policy checks, while the agent can retrieve additional context and reason about uncertainty. Neither should independently assume operational consequences unsupported by evidence.

- An agent can decide which tools to invoke based on the task.
- Tool results provide additional context for LLM-based risk assessment.
- Tool-call limits help control agent execution.
- Confirmed configuration dependencies do not automatically imply
  high risk. Operational impact must be supported by evidence.
- Clear risk policies improve consistency in agent recommendations.

### Deliverable

A working Agentic AI network configuration reviewer capable of
selecting read-only tools, investigating network context, and
producing evidence-based risk assessments.

### Next Steps – Day 7

Integrate the existing rule engine, LLM reviewer, and tool-using agent
into a LangGraph workflow.