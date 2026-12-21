from risk_reviewer.schemas import ReviewResult, RiskLevel, Action, VerificationResult, Finding, RiskCategory
from types import SimpleNamespace
from risk_reviewer.graph import (
    graph,
    aggregation_node,
    verification_node,
    apply_human_decision_node,
    format_agent_context,
    ReviewState,
)
from langgraph.types import Command
from langgraph.errors import GraphInterrupt
from risk_reviewer.graph import human_review_node
import pytest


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
        "verification_result": VerificationResult(passed=True),
        "agent_review": {
            "status": "finished",
            "reason": None,
            "messages": [],
},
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
        "verification_result": VerificationResult(passed=True),
        "agent_review": {
            "status": "finished",
            "reason": None,
            "messages": [],
},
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
        "verification_result": VerificationResult(passed=True),
        "agent_review": {
            "status": "finished",
            "reason": None,
            "messages": [],
},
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


def test_verification_node_is_connected_in_graph():
    graph_structure = graph.get_graph()

    edges = {
        (edge.source, edge.target)
        for edge in graph_structure.edges
    }

    assert "verification" in graph_structure.nodes
    assert ("llm_review", "verification") in edges
    assert ("verification", "aggregation") in edges

def test_verification_node_accepts_valid_evidence():
    from risk_reviewer.schemas import Finding, RiskCategory

    review = ReviewResult(
        risk=RiskLevel.MEDIUM,
        findings=[
            Finding(
                category=RiskCategory.ROUTING,
                risk=RiskLevel.MEDIUM,
                cited_lines=["+ neighbor 10.0.0.2 remote-as 65002"],
                explanation="BGP configuration changed.",
            )
        ],
        action=Action.REVIEW,
    )

    state = {
        "diff": "+ neighbor 10.0.0.2 remote-as 65002",
        "llm_review": review,
    }

    result = verification_node(state)

    assert result["verification_result"].passed is True
    assert result["verification_result"].errors == []


def test_verification_node_rejects_invalid_evidence():
    from risk_reviewer.schemas import Finding, RiskCategory

    review = ReviewResult(
        risk=RiskLevel.MEDIUM,
        findings=[
            Finding(
                category=RiskCategory.ROUTING,
                risk=RiskLevel.MEDIUM,
                cited_lines=["+ neighbor 10.0.0.3 remote-as 65003"],
                explanation="BGP configuration changed.",
            )
        ],
        action=Action.REVIEW,
    )

    state = {
        "diff": "+ neighbor 10.0.0.2 remote-as 65002",
        "llm_review": review,
    }

    result = verification_node(state)

    assert result["verification_result"].passed is False
    assert len(result["verification_result"].errors) == 1

def test_human_review_node_interrupts_and_resumes():
    from langgraph.graph import StateGraph, START, END
    from langgraph.checkpoint.memory import MemorySaver
    from risk_reviewer.graph import human_review_node

    builder = StateGraph(ReviewState)

    builder.add_node("human_review", human_review_node)
    builder.add_node("apply_human_decision", apply_human_decision_node)

    builder.add_edge(START, "human_review")
    builder.add_edge("human_review", "apply_human_decision")
    builder.add_edge("apply_human_decision", END)

    test_graph = builder.compile(checkpointer=MemorySaver())

    final_review = ReviewResult(
        risk=RiskLevel.MEDIUM,
        findings=[],
        action=Action.REVIEW,
    )

    initial_state = {
        "device": "R1",
        "diff": "+ neighbor 10.0.0.2 remote-as 65002",
        "rule_review": ReviewResult(
                    risk=RiskLevel.LOW,
                    findings=[],
                    action=Action.APPROVE,
),
        "llm_review": None,
        "agent_review": None,
        "final_review": final_review,
        "verification_result": None,
        "human_decision": None,
        "reviewer_note": None,
        "human_review_status": None,
    }

    config = {
        "configurable": {
            "thread_id": "test-human-review-001"
        }
    }

    paused_result = test_graph.invoke(initial_state, config)

    assert paused_result["human_decision"] is None
    assert paused_result["human_review_status"] is None

    resumed_result = test_graph.invoke(
        Command(
            resume={
                "decision": "approve",
                "reviewer_note": "Reviewed and approved.",
            }
        ),
        config,
    )

    assert resumed_result["human_decision"] == "approve"
    assert resumed_result["reviewer_note"] == "Reviewed and approved."
    assert resumed_result["effective_action"] == Action.APPROVE
    assert resumed_result["human_review_status"] == "approved"

def test_human_approval_sets_effective_action():
    state = {
        "human_decision": "approve",
        "reviewer_note": "Reviewed and approved.",
        "rule_review": ReviewResult(
            risk=RiskLevel.LOW,
            findings=[],
            action=Action.APPROVE,
        ),
        "agent_review": {
            "status": "finished",
            "reason": None,
            "messages": [],
},
    }

    result = apply_human_decision_node(state)

    assert result["effective_action"] == Action.APPROVE
    assert result["human_review_status"] == "approved"

def test_human_rejection_sets_effective_action():
    state = {
        "human_decision": "reject",
        "reviewer_note": "Risk is unacceptable.",
        "rule_review": ReviewResult(
            risk=RiskLevel.LOW,
            findings=[],
            action=Action.APPROVE,
        ),
        "agent_review": {
            "status": "finished",
            "reason": None,
            "messages": [],
},
    }

    result = apply_human_decision_node(state)

    assert result["effective_action"] == Action.BLOCK
    assert result["human_review_status"] == "rejected"

def test_invalid_human_decision_raises_error():
    state = {
        "human_decision": "maybe",
        "reviewer_note": "Not sure.",
        "rule_review": None,
    }

    with pytest.raises(ValueError, match="Decision must be approve or reject"):
        apply_human_decision_node(state)

def test_rule_engine_high_cannot_be_overridden():
    state = {
        "human_decision": "approve",
        "reviewer_note": "I approve this change.",
        "rule_review": ReviewResult(
            risk=RiskLevel.HIGH,
            findings=[],
            action=Action.BLOCK,
        ),
    }

    with pytest.raises(ValueError, match="cannot be overridden"):
        apply_human_decision_node(state)

def test_missing_reviewer_note_raises_error():
    state = {
        "human_decision": "approve",
        "reviewer_note": "   ",
        "rule_review": None,
    }

    with pytest.raises(ValueError, match="Reviewer note is required"):
        apply_human_decision_node(state)

def test_missing_rule_review_raises_error():
    state = {
        "human_decision": "approve",
        "reviewer_note": "Approved after reviewing findings",
        "rule_review": None,
    }

    with pytest.raises(ValueError, match="Rule review is required for human decision"):
        apply_human_decision_node(state)

def test_automatic_approval_sets_effective_action():
    state = {
        "rule_review": ReviewResult(
            risk=RiskLevel.LOW,
            findings=[],
            action=Action.APPROVE,
        ),
        "llm_review": ReviewResult(
            risk=RiskLevel.LOW,
            findings=[],
            action=Action.APPROVE,
        ),
        "verification_result": VerificationResult(passed=True),
        "agent_review": {
            "status": "finished",
            "reason": None,
            "messages": [],
},
    }

    result = aggregation_node(state)

    assert result["effective_action"] == Action.APPROVE
    assert result["human_review_status"] == "not_required"

def test_automatic_block_sets_effective_action():
    state = {
        "rule_review": ReviewResult(
            risk=RiskLevel.HIGH,
            findings=[],
            action=Action.BLOCK,
        ),
        "llm_review": ReviewResult(
            risk=RiskLevel.MEDIUM,
            findings=[],
            action=Action.REVIEW,
        ),
        "verification_result": VerificationResult(passed=True),
        "agent_review": {
            "status": "finished",
            "reason": None,
            "messages": [],
},
    }

    result = aggregation_node(state)

    assert result["effective_action"] == Action.BLOCK
    assert result["human_review_status"] == "not_required"

def test_invalid_evidence_requires_human_review():
    from risk_reviewer.graph import verification_node, aggregation_node

    diff = "+ interface GigabitEthernet0/5"

    rule_review = ReviewResult(
        risk=RiskLevel.LOW,
        findings=[],
        action=Action.APPROVE,
    )

    llm_review = ReviewResult(
        risk=RiskLevel.HIGH,
        findings=[
            Finding(
                category=RiskCategory.INTERFACE,
                risk=RiskLevel.HIGH,
                cited_lines=["+ interface GigabitEthernet0/99"],
                explanation="Test invalid evidence",
            )
        ],
        action=Action.BLOCK,
    )

    agent_review = {
        "status": "finished",
        "reason": None,
        "messages": [],
    }

    state = {
        "diff": diff,
        "rule_review": rule_review,
        "llm_review": llm_review,
        "agent_review": agent_review,
    }

    verification_update = verification_node(state)
    state.update(verification_update)

    result = aggregation_node(state)

    assert state["verification_result"].passed is False
    assert result["final_review"].action == Action.REVIEW
    assert result["effective_action"] is None
    assert result["human_review_status"] == "pending"