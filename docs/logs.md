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

## Day 7 – LangGraph Orchestration

### Objective

Integrate the deterministic rule engine, tool-using context agent, and structured LLM reviewer into a sequential LangGraph workflow. Aggregate their assessments into a final risk rating and recommended action.

### Implementation

1. Created `src/risk_reviewer/graph.py` to define the LangGraph workflow.
2. Implemented a shared `ReviewState` using `TypedDict` to maintain the device, configuration diff, individual reviews, agent investigation results, and final review.
3. Implemented four workflow nodes:
   - **Rule engine node:** Executes the deterministic `review_config()` function.
   - **Context agent node:** Uses the existing tool-using agent to investigate relevant network dependencies through read-only tools.
   - **LLM review node:** Generates a structured `ReviewResult` using the configuration diff and context investigation evidence.
   - **Aggregation node:** Combines rule-engine and LLM findings to produce the final assessment.
4. Connected the nodes using LangGraph `StateGraph`, `START`, and `END`.
5. Implemented `format_agent_context()` to preserve tool results, investigation summaries, lookup errors, and limitations before passing context to the LLM reviewer.
6. Added explicit warnings when the context investigation is incomplete or no network tools were called.
7. Moved the reusable `run_review()` wrapper from `scripts/run_agent.py` to `src/risk_reviewer/agent_runner.py` and updated imports.

### Aggregation Policy

The final risk is determined by the highest severity returned by the rule engine and LLM reviewer.

| Condition | Final action |
|---|---|
| Rule engine identifies HIGH risk | BLOCK |
| LLM identifies HIGH risk, but rule engine does not | REVIEW |
| Highest identified risk is MEDIUM | REVIEW |
| Both reviewers identify LOW risk | APPROVE |

This policy gives deterministic rule-based HIGH findings blocking authority while avoiding automatic blocking based solely on a potentially variable LLM assessment.

Findings from both reviewers are preserved in the final result.

### End-to-End Validation

Executed the complete workflow using a prefix-list removal scenario on device R1.

**Context investigation:**
- Confirmed that prefix-list `ALLOW-CUST` is referenced by BGP neighbor `10.0.0.2` in the outbound direction.
- Identified the limitation that the lookup checks BGP references but not every possible configuration reference.

**Review results:**

| Component | Risk | Action |
|---|---|---|
| Rule engine | LOW | APPROVE |
| Context agent | Investigation completed | — |
| LLM reviewer | MEDIUM | REVIEW |
| Final aggregation | MEDIUM | REVIEW |

The LLM reviewer used the confirmed BGP dependency as evidence while acknowledging that the exact operational impact was not established.

### Tests

- Added seven tests in `tests/test_graph.py`.
- Tested aggregation policy and finding preservation.
- Tested context formatting, including tool evidence and agent summaries.
- Tested handling of missing tool calls and incomplete investigations.
- Verified tool-call exhaustion through a manual integration test.
- Executed an end-to-end graph smoke test using Gemini and the synthetic network snapshot.
- Full pytest suite: **58 passed**.
- 17 non-blocking LangSmith dependency deprecation warnings.

### Key Learnings

- LangGraph provides a structured way to orchestrate multiple AI and deterministic components through shared state.
- Each node has a distinct responsibility and communicates through state updates.
- Context investigation and risk assessment should remain separate responsibilities.
- Tool results must retain their limitations when passed to downstream LLMs.
- Aggregation policies determine how deterministic and probabilistic assessments influence the final decision.
- A successful unit test suite does not replace end-to-end workflow validation.

### Limitations

- The network context is based on a synthetic snapshot, not live network devices.
- The context agent's investigation is limited to the available read-only tools.
- The LLM's assessment can vary between runs.
- The workflow is currently sequential and does not include human approval or a separate verification node.
- The current workflow has been validated against representative synthetic scenarios, not production network changes.

### Deliverable

A working sequential LangGraph workflow integrating the deterministic rule engine, tool-using network context agent, and structured LLM reviewer into a unified configuration risk assessment pipeline.

### Next Steps – Day 8

Implement verification and safety checks, human-in-the-loop approval for high-risk changes, and LangSmith tracing and evaluation.

## Day 8 — Verification, Human-in-the-Loop and Observability

### Objective

Strengthen the LangGraph workflow with evidence verification, human approval, deterministic safety enforcement, and LangSmith tracing.

### 1. Evidence Verification

- Created `src/risk_reviewer/verification.py`.
- Implemented `verify_cited_lines()` to validate whether every cited line exists exactly in the original configuration diff.
- Added `VerificationResult` schema containing verification status, errors, and warnings.
- Integrated the verification node into the LangGraph workflow.
- Invalid or missing evidence results in REVIEW rather than automatic approval or rejection.

**Important limitation:** Verification checks exact line existence. It does not establish semantic correctness of the finding or explanation.

### 2. Risk Aggregation and Safety Enforcement

- Updated aggregation logic to incorporate verification results.
- Ensured verification failures require human review.
- Ensured incomplete context-agent investigations require human review.
- Preserved the deterministic rule-engine HIGH hard-block policy.
- Kept LLM-only HIGH findings subject to human review.
- Preserved findings from both the rule engine and LLM reviewer.

### 3. Human-in-the-Loop Approval

- Implemented conditional routing for reviews requiring human intervention.
- Integrated LangGraph `interrupt()` to pause execution and request a human decision.
- Added `MemorySaver` checkpointing to preserve workflow state during interruption.
- Implemented resume handling through human approval or rejection.
- Added mandatory reviewer notes.
- Added validation for invalid decisions and missing reviewer notes.
- Separated `final_review` from `effective_action` to preserve the original AI assessment and record the human decision independently.
- Enforced that deterministic rule-engine HIGH findings cannot be overridden through the normal approval flow.

### 4. Testing and Validation

Added and extended tests covering:

- Verification of valid, invalid, and missing evidence.
- Verification failures resulting in REVIEW.
- Rule-engine HIGH resulting in BLOCK even when verification fails.
- Missing verification results.
- Human-review interruption and resumption.
- Human approval and rejection.
- Invalid human decisions and missing reviewer notes.
- Automatic approval and blocking behaviour.

**End-to-end scenarios tested:**

| Scenario | Verification | Final action |
|---|---|---|
| Benign interface description change | Passed | APPROVE |
| Telnet enabled on VTY lines | Passed | BLOCK |

**Node-level integration test:**

| Scenario | Verification | Final action |
|---|---|---|
| Invalid LLM-cited evidence | Failed | REVIEW |

The invalid-evidence scenario tested the verification and aggregation nodes together. It was not executed through the complete compiled LangGraph workflow.

### 5. LangSmith Observability

- Configured LangSmith tracing through environment variables stored in `.env`.
- Reused the existing `python-dotenv` setup.
- Created the LangSmith project `config-risk-reviewer`.
- Successfully captured an end-to-end LangGraph execution.
- Inspected node-level traces for verification and aggregation.
- Confirmed that inputs, outputs, model calls, and tool executions are visible.

**Observed trace metrics:**
- Total execution time: 4.64 seconds.
- Total runs: 19.
- Token usage: approximately 2.833K.
- Estimated execution cost: $0.0014.

### 6. Risk Policy Documentation

- Updated `docs/risk_policy.md` to Version 1.1.
- Documented exact evidence verification requirements.
- Documented human-review and reviewer-note requirements.
- Clarified the distinction between LLM-only HIGH and deterministic rule-engine HIGH.
- Documented the unconditional hard-block policy.

### Test Results

- Full pytest suite: **77 passed**.
- No test failures.
- 17 non-blocking LangSmith dependency deprecation warnings under Python 3.14.

### Key Learnings

- Structured output and exact evidence validation are separate responsibilities.
- Evidence existence does not guarantee semantic correctness.
- LangGraph interrupts enable human decisions within an automated workflow.
- Checkpointing is necessary to preserve state across interruption and resumption.
- Separating AI assessment from the effective decision improves auditability.
- Deterministic safety rules should retain authority over probabilistic LLM assessments.
- LangSmith provides visibility into model calls, tool usage, node execution, and workflow performance.

### Limitations

- `MemorySaver` provides in-memory checkpointing and does not provide durable persistence across process restarts.
- Evidence verification checks line existence, not semantic support.
- Network context remains based on synthetic data.
- LangSmith tracing provides observability but does not independently validate assessment correctness.
- Duplicate findings describing the same underlying issue may still appear in the aggregated review.

### Deliverable

A sequential LangGraph-based Config Risk Reviewer with evidence verification, conditional human approval, deterministic hard-block enforcement, checkpointing, and LangSmith observability.

### Next Steps

- Review and resolve duplicate findings where appropriate.
- Perform final documentation and Git review.
- Validate the complete workflow and confirm the repository is ready for the next development phase.