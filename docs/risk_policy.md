# Network Configuration Risk Policy

**Version:** 1.1
**Status:** Updated — verification and human-review policies implemented
**Project:** Config Risk Reviewer

## 1. Purpose

Define consistent rules for assessing network configuration changes.

The reviewer must:
- Identify what changed.
- Explain the potential network or security impact.
- Assign a risk level.
- Recommend an action.
- Support every finding with exact evidence from the supplied diff.

The reviewer must never invent configuration state or assume missing context.

## 2. Risk levels and actions

| Risk | Definition | Workflow behaviour |
|---|---|---|
| Low | Cosmetic, benign or semantically equivalent change with no meaningful risk identified | APPROVE if verification passes and context investigation is complete |
| Medium | Operational or security impact is possible, or additional context is required | REVIEW |
| High | Explicitly introduces a serious security exposure or removes a critical security or operational control | Rule-engine HIGH → BLOCK; LLM-only HIGH → REVIEW |

### Risk assessment principles

- Assess the actual impact, not merely the configuration command being modified.
- A routing, interface or Layer 2 change is not automatically high risk.
- Consider the scope and potential consequences of the change.
- Do not classify a change as high risk without supporting evidence.
- When important context is missing, explain the uncertainty and recommend review.

## 3. Risk categories

### management_plane_exposure
Changes affecting access to network device management.

Examples:
- Enabling Telnet for remote management.
- Exposing management interfaces.
- Weakening management-plane access restrictions.
- Enabling insecure SNMP access.

### routing_protocol_change
Changes affecting routing protocols or routing behaviour.

Examples:
- Adding or removing BGP neighbours.
- Modifying OSPF parameters.
- Changing routing relationships.
- Changing default routes.

### route_filtering_loosened
Changes that explicitly weaken or remove route-filtering controls.

Examples:
- Removing a prefix-list that is referenced by a routing policy.
- Removing or weakening route-maps.
- Broadening permitted route prefixes.

Do not assume filtering is absent simply because it is not shown in the diff.

### interface_change
Changes affecting interface behaviour.

Examples:
- Changing MTU.
- Changing interface state.
- Modifying interface addressing or operational parameters.

### authentication_change
Changes affecting authentication and access-control mechanisms.

Examples:
- Changing TACACS server configuration.
- Modifying AAA authentication methods.
- Removing local authentication fallback.
- Changing enable authentication.

### security_hygiene
Changes involving insecure configurations or security hardening.

Examples:
- Weak credentials.
- Insecure management protocols.
- Weak SNMP community configurations.
- Removal of security protections.

### layer2_change
Changes affecting Layer 2 switching and spanning-tree behaviour.

Examples:
- Changing trunk VLAN membership.
- Modifying spanning-tree priority.
- Changing switching modes.

### infrastructure_services_change
Changes affecting supporting network services.

Examples:
- NTP server changes.
- Syslog server changes.
- Logging configuration.
- DNS configuration.

### benign
Changes with no meaningful security or operational impact.

Examples:
- Description changes.
- Banner wording changes.
- Prefix-list sequence renumbering when the permitted prefixes remain unchanged.

## 4. Evidence and uncertainty rules

1. Every finding must cite exact lines from the supplied diff.
2. Never invent configuration lines.
3. Never assume a configuration or security control is absent merely because it is not shown.
4. Distinguish between confirmed risks and potential risks.
5. When additional configuration context is required, explicitly identify what is missing.
6. Do not create multiple findings for the same underlying issue unless they represent distinct risks.
7. Do not force a high-risk classification simply because a change affects a critical protocol.

## 5. Evidence verification and human review

### Evidence verification

1. Every cited line must exactly match a line in the original supplied diff.
2. A finding without supporting evidence must fail verification.
3. Invalid or missing evidence must result in REVIEW rather than automatic approval or rejection.
4. Verification confirms that cited lines exist; it does not establish that the explanation, risk classification or claimed impact is semantically correct.
5. Verification failures must be investigated before an operational decision is made.

### Human-review policy

1. LLM-only HIGH findings must be sent for human review.
2. MEDIUM-risk findings must be sent for human review.
3. Verification failures must be sent for human review.
4. Incomplete context-agent investigations must be sent for human review.
5. A human reviewer must explicitly approve or reject the proposed change.
6. A reviewer note is mandatory when recording a decision.
7. Human approval results in an effective action of APPROVE; rejection results in BLOCK.
8. The original AI assessment must remain unchanged. The human decision must be recorded separately as the effective action.

### Deterministic hard-block policy

1. A HIGH-risk finding from the deterministic rule engine results in an unconditional BLOCK.
2. This hard block cannot be overridden through the normal human approval flow.
3. The system must preserve the original findings and evidence supporting the hard block.

## 6. Important assessment examples

| Change | Assessment principle |
|---|---|
| New eBGP neighbour | Identify the routing change; do not assume route filtering is absent |
| Removal of a referenced prefix-list | Identify the potential routing-policy impact |
| Removal of local AAA fallback | Assess authentication availability and lockout implications |
| OSPF timer modification | Consider adjacency and compatibility impact |
| Addition of a VLAN to a trunk | Consider network scope and intended VLAN design |
| STP priority modification | Consider root bridge election and topology |
| Prefix-list sequence renumbering | Compare actual permitted prefixes, not just sequence numbers |
| MOTD wording modification | Treat as benign unless the change affects a meaningful security control |
| Logging buffer size modification | Assess operational impact rather than automatically treating it as a security issue |

## 7. Safety requirements

- The reviewer is read-only.
- It must never apply configuration changes.
- It must never execute commands that modify network devices.
- LLM-only HIGH findings require human review before operational approval.
- Deterministic rule-engine HIGH findings result in an unconditional BLOCK.
- Rule-engine HIGH findings cannot be overridden through the normal human approval flow.
- The reviewer must communicate uncertainty instead of presenting assumptions as facts.

## 8. Evaluation principles

Evaluate the reviewer on:
- Risk classification.
- Recommended action.
- Category identification.
- Evidence accuracy.
- Ability to communicate uncertainty.

A correct structured response does not automatically mean a correct risk assessment.

Evaluation results must distinguish between development examples and genuinely unseen test examples.

**Policy status:** Updated — Version 1.1. Verification and human-review policies implemented and tested.