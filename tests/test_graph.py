from risk_reviewer.schemas import ReviewResult, RiskLevel, Action
from types import SimpleNamespace
from risk_reviewer.graph import (
    aggregation_node,
    format_agent_context,
    ReviewState,
)

def test_llm_high_rule_low_returns_review():
    rule_review = ReviewResult(
        risk=RiskLevel.LOW,
        findings=[],
        action=Action.APPROVE,
    )

    llm_review = ReviewResult(
        risk=RiskLevel.HIGH,
        findings=[],
        action=Action.BLOCK,
    )

    state = {
        "rule_review": rule_review,
        "llm_review": llm_review,
    }

    result = aggregation_node(state)

    assert result["final_review"].risk == RiskLevel.HIGH
    assert result["final_review"].action == Action.REVIEW

def test_rule_high_llm_medium_returns_block():
    rule_review = ReviewResult(
        risk=RiskLevel.HIGH,
        findings=[],
        action=Action.BLOCK,
    )

    llm_review = ReviewResult(
        risk=RiskLevel.MEDIUM,
        findings=[],
        action=Action.REVIEW,
    )

    state = {
        "rule_review": rule_review,
        "llm_review": llm_review,
    }

    result = aggregation_node(state)

    assert result["final_review"].risk == RiskLevel.HIGH
    assert result["final_review"].action == Action.BLOCK

def test_aggregation_preserves_findings():
    from risk_reviewer.schemas import Finding, RiskCategory

    rule_finding = Finding(
        category=RiskCategory.MGMT_PLANE,
        risk=RiskLevel.HIGH,
        cited_lines=["+ snmp-server community private RO"],
        explanation="Weak SNMP community detected by rule engine",
    )

    llm_finding = Finding(
        category=RiskCategory.INFRA_SERVICES,
        risk=RiskLevel.MEDIUM,
        cited_lines=["+ snmp-server community private RO"],
        explanation="Potential information disclosure identified by LLM",
    )

    rule_review = ReviewResult(
        risk=RiskLevel.HIGH,
        findings=[rule_finding],
        action=Action.BLOCK,
    )

    llm_review = ReviewResult(
        risk=RiskLevel.MEDIUM,
        findings=[llm_finding],
        action=Action.REVIEW,
    )

    state = {
        "rule_review": rule_review,
        "llm_review": llm_review,
    }

    result = aggregation_node(state)

    assert len(result["final_review"].findings) == 2
    assert result["final_review"].findings[0] == rule_finding
    assert result["final_review"].findings[1] == llm_finding


def test_format_agent_context_preserves_tool_results():
    tool_message = SimpleNamespace(
        type="tool",
        name="check_prefix_list_reference_tool",
        content='{"referenced": true}',
    )

    agent_review = {
        "status": "finished",
        "reason": None,
        "messages": [tool_message],
    }

    context = format_agent_context(agent_review)

    assert "check_prefix_list_reference_tool" in context
    assert '{"referenced": true}' in context


def test_format_agent_context_preserves_agent_summary():
    ai_message = SimpleNamespace(
        type="ai",
        content="SNMP configuration could not be verified.",
        tool_calls=[],
    )

    agent_review = {
        "status": "finished",
        "reason": None,
        "messages": [ai_message],
    }

    context = format_agent_context(agent_review)

    assert "Investigation summary and limitations" in context
    assert "SNMP configuration could not be verified." in context


def test_format_agent_context_marks_no_tool_scenario():
    ai_message = SimpleNamespace(
        type="ai",
        content="No relevant tools were available.",
        tool_calls=[],
    )

    agent_review = {
        "status": "finished",
        "reason": None,
        "messages": [ai_message],
    }

    context = format_agent_context(agent_review)

    assert "No network context tools were called" in context
    assert "Network context has not been verified" in context


def test_format_agent_context_warns_about_incomplete_investigation():
    agent_review = {
        "status": "incomplete",
        "reason": "Tool-call limit reached",
        "messages": [],
    }

    context = format_agent_context(agent_review)

    assert "incomplete" in context.lower()
    assert "WARNING" in context
    assert "dependency does not exist" in context
