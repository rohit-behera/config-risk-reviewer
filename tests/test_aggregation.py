
from risk_reviewer.schemas import (
    Finding,
    RiskCategory,
    RiskLevel,
    Action,
    ReviewResult,
    VerificationResult
)
from risk_reviewer.rules import aggregate_all_findings
from risk_reviewer.graph import aggregation_node
import pytest


def test_empty_findings_approve():
    result = aggregate_all_findings([])

    assert result.risk == RiskLevel.LOW
    assert result.action == Action.APPROVE


def test_low_risk_findings_approve():
    findings = [
        Finding(
            category=RiskCategory.BENIGN,
            risk=RiskLevel.LOW,
            cited_lines=["+ description Uplink"],
            explanation="Description changed.",
        )
    ]

    result = aggregate_all_findings(findings)

    assert result.risk == RiskLevel.LOW
    assert result.action == Action.APPROVE


def test_medium_risk_findings_require_review():
    findings = [
        Finding(
            category=RiskCategory.ROUTING,
            risk=RiskLevel.MEDIUM,
            cited_lines=["+ ip ospf hello-interval 5"],
            explanation="OSPF timer changed.",
        )
    ]

    result = aggregate_all_findings(findings)

    assert result.risk == RiskLevel.MEDIUM
    assert result.action == Action.REVIEW


def test_high_risk_findings_block():
    findings = [
        Finding(
            category=RiskCategory.MGMT_PLANE,
            risk=RiskLevel.HIGH,
            cited_lines=["+ transport input telnet"],
            explanation="Telnet enabled.",
        )
    ]

    result = aggregate_all_findings(findings)

    assert result.risk == RiskLevel.HIGH
    assert result.action == Action.BLOCK


def test_high_risk_overrides_medium_risk():
    findings = [
        Finding(
            category=RiskCategory.ROUTING,
            risk=RiskLevel.MEDIUM,
            cited_lines=["+ ip ospf hello-interval 5"],
            explanation="Routing change.",
        ),
        Finding(
            category=RiskCategory.MGMT_PLANE,
            risk=RiskLevel.HIGH,
            cited_lines=["+ transport input telnet"],
            explanation="Telnet enabled.",
        ),
    ]

    result = aggregate_all_findings(findings)

    assert result.risk == RiskLevel.HIGH
    assert result.action == Action.BLOCK
    assert len(result.findings) == 2


def test_verification_failure_requires_review():
    rule_review = ReviewResult(
        risk=RiskLevel.LOW,
        findings=[],
        action=Action.APPROVE
    )

    llm_review = ReviewResult(
        risk=RiskLevel.LOW,
        findings=[],
        action=Action.APPROVE
    )

    verification_result = VerificationResult(
        passed=False,
        errors=["Cited line not found in diff"]
    )

    state = {
        "rule_review": rule_review,
        "llm_review": llm_review,
        "verification_result": verification_result,
        "agent_review": {
    "status": "finished",
    "reason": None,
    "messages": []
}
    }

    result = aggregation_node(state)

    assert result["final_review"].action == Action.REVIEW


def test_rule_engine_high_blocks_even_if_verification_fails():
    rule_review = ReviewResult(
        risk=RiskLevel.HIGH,
        findings=[],
        action=Action.BLOCK
    )

    llm_review = ReviewResult(
        risk=RiskLevel.LOW,
        findings=[],
        action=Action.APPROVE
    )

    verification_result = VerificationResult(
        passed=False,
        errors=["Evidence verification failed"]
    )

    state = {
        "rule_review": rule_review,
        "llm_review": llm_review,
        "verification_result": verification_result,
        "agent_review": {
    "status": "finished",
    "reason": None,
    "messages": []
}
    }

    result = aggregation_node(state)

    assert result["final_review"].action == Action.BLOCK


def test_missing_verification_result_raises_error():
    rule_review = ReviewResult(
        risk=RiskLevel.LOW,
        findings=[],
        action=Action.APPROVE
    )

    llm_review = ReviewResult(
        risk=RiskLevel.LOW,
        findings=[],
        action=Action.APPROVE
    )

    state = {
        "rule_review": rule_review,
        "llm_review": llm_review,
        "verification_result": None,
        "agent_review": {
    "status": "finished",
    "reason": None,
    "messages": []
}
    }

    with pytest.raises(ValueError, match="Verification result is required"):
        aggregation_node(state)
