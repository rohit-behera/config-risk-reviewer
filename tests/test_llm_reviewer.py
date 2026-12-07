from risk_reviewer.schemas import (
    ReviewResult,
    RiskLevel,
    RiskCategory,
    Action,
    Finding,
)


def test_review_result_structure():
    result = ReviewResult(
        risk=RiskLevel.HIGH,
        findings=[
            Finding(
                category=RiskCategory.MGMT_PLANE,
                risk=RiskLevel.HIGH,
                cited_lines=["+ transport input telnet"],
                explanation="Telnet exposes management traffic.",
            )
        ],
        action=Action.BLOCK,
    )

    assert result.risk == RiskLevel.HIGH
    assert result.action == Action.BLOCK
    assert len(result.findings) == 1