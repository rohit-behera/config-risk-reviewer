from risk_reviewer.rules import review_config
from risk_reviewer.schemas import RiskLevel, Action


def test_reviewer_blocks_telnet():
    diff = """
+ transport input telnet
"""
    result = review_config(diff)

    assert result.risk == RiskLevel.HIGH
    assert result.action == Action.BLOCK
    assert len(result.findings) > 0


def test_reviewer_approves_benign_change():
    diff = """
 interface GigabitEthernet0/1
+ description Uplink connection
"""
    result = review_config(diff)

    assert result.risk == RiskLevel.LOW
    assert result.action == Action.APPROVE
    assert result.findings == []