from risk_reviewer.verification import verify_cited_lines
from risk_reviewer.schemas import ReviewResult, Finding, RiskCategory, RiskLevel, Action

def test_valid_evidence():
    diff = "- no ip prefix-list ALLOW-CUST"
    finding = Finding(category=RiskCategory.ROUTING, risk=RiskLevel.HIGH, cited_lines=["- no ip prefix-list ALLOW-CUST"], explanation='Demo explanation')
    review = ReviewResult(risk = RiskLevel.HIGH, findings=[finding],action= Action.BLOCK)

    verification_result = verify_cited_lines(diff, review)

    assert verification_result.passed is True

def test_invalid_evidence():
    diff = "- no ip prefix-list ALLOW-CUST"
    finding = Finding(category=RiskCategory.ROUTING, risk=RiskLevel.HIGH, cited_lines=["- no ip prefix-list WRONG-LIST"], explanation='Demo explanation')
    review = ReviewResult(risk = RiskLevel.HIGH, findings=[finding],action= Action.BLOCK)

    verification_result = verify_cited_lines(diff, review)

    assert verification_result.passed is False

def test_missing_evidence():
    diff = "- no ip prefix-list ALLOW-CUST"
    finding = Finding(category=RiskCategory.ROUTING, risk=RiskLevel.HIGH, cited_lines=[], explanation='Demo explanation')
    review = ReviewResult(risk = RiskLevel.HIGH, findings=[finding],action= Action.BLOCK)

    verification_result = verify_cited_lines(diff, review)

    assert verification_result.passed is False
