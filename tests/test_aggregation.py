
from risk_reviewer.schemas import (
    Finding,
    RiskCategory,
    RiskLevel,
    Action,
)
from risk_reviewer.rules import aggregate_all_findings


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
