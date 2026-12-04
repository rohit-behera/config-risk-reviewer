import pytest
from pydantic import ValidationError
from risk_reviewer.schemas import ReviewResult, Finding, RiskLevel, RiskCategory, Action, RiskLevel


def test_valid_result():
    result = ReviewResult(
        risk=RiskLevel.HIGH,
        findings=[
            Finding(
                category=RiskCategory.ROUTE_FILTER,
                cited_lines=["- ip prefix-list ALLOW-CUST seq 10 permit 10.1.0.0/16"],
                risk = RiskLevel.HIGH,
                explanation="Prefix-list limiting BGP advertisements was removed.",
            )
        ],
        action=Action.BLOCK,
    )
    assert result.risk == RiskLevel.HIGH


def test_invalid_risk_rejected():
    with pytest.raises(ValidationError):
        ReviewResult(risk="catastrophic", findings=[], action=Action.BLOCK)