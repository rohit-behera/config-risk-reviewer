from typing import TypedDict
from langgraph.types import interrupt, Command
from risk_reviewer.schemas import ReviewResult, RiskLevel, Action, VerificationResult
from risk_reviewer.schemas import ConfigDiff
from risk_reviewer.rules import review_config
from risk_reviewer.llm_reviewer import review_with_llm
from risk_reviewer.agent_runner import run_review
from langgraph.graph import StateGraph, START, END
from textwrap import dedent
from risk_reviewer.verification import verify_cited_lines
from langgraph.checkpoint.memory import MemorySaver

class ReviewState(TypedDict):
    device: str
    diff: str
    rule_review: ReviewResult | None
    llm_review: ReviewResult | None
    agent_review: dict | None
    final_review: ReviewResult | None
    verification_result: VerificationResult | None
    human_decision: str | None
    reviewer_note: str | None
    human_review_status: str | None
    effective_action: Action | None

#node_functions
def rule_engine_node(state: ReviewState):
    result = review_config(state["diff"])

    return {
        "rule_review": result
    }

def context_agent_node(state: ReviewState):
    result = run_review(
        device=state["device"],
        diff=state["diff"],
        review_instruction="""
    Investigate whether additional network context is needed.

    Use relevant read-only tools to verify dependencies.
    Return the tool evidence, lookup errors, and limitations.

    Do not provide a final risk rating or recommended action.
    Do not infer that something is absent beyond the scope of
    the tools used.
    """
    )

    return {"agent_review": result}

def format_agent_context(agent_review: dict) -> str:
    messages = agent_review["messages"]

    context_parts = [
        f"Context investigation status: {agent_review['status']}",
        f"Investigation reason: {agent_review['reason']}",
    ]

    # Preserve raw tool results as evidence.
    for message in messages:
        if message.type == "tool":
            context_parts.append(
                f"Tool: {message.name}\n"
                f"Result: {message.content}"
            )

    # Extract the agent's final investigation summary.
    for message in reversed(messages):
        if message.type == "ai" and not getattr(message, "tool_calls", None):
            content = message.content

            if isinstance(content, list):
                content = "\n".join(
                    item["text"]
                    for item in content
                    if isinstance(item, dict)
                    and item.get("type") == "text"
                )

            if content:
                context_parts.append(
                    f"Investigation summary and limitations:\n{content}"
                )
            break

    if agent_review["status"] == "incomplete":
        context_parts.append(
            "WARNING: Context investigation was incomplete. "
            "Do not treat missing tool evidence as confirmation "
            "that a dependency does not exist."
        )

    if not any(message.type == "tool" for message in messages):
        context_parts.append(
            "No network context tools were called. "
            "Network context has not been verified."
        )

    return "\n\n".join(context_parts)


def llm_review_node(state: ReviewState):
    config_diff = ConfigDiff(
        device=state["device"],
        diff=state["diff"]
    )

    context = format_agent_context(state["agent_review"])

    result = review_with_llm(
    config_diff,
    context=context,
)

    return {"llm_review": result}

def verification_node(state: ReviewState):
    diff = state['diff']
    llm_review = state['llm_review']

    if llm_review is None:
        raise ValueError("LLM review is required for verification")

    verification_result = verify_cited_lines(diff, llm_review)

    return {'verification_result': verification_result}


def aggregation_node(state: ReviewState):
    rule_review = state["rule_review"]
    llm_review = state["llm_review"]
    agent_review = state["agent_review"]
    verification_result = state["verification_result"]

    if rule_review is None or llm_review is None:
        raise ValueError("Both reviews are required for aggregation")
    if agent_review is None:
        raise ValueError("Context agent review is required for aggregation")

    if verification_result is None:
        raise ValueError("Verification result is required for aggregation")

    severity = {
        RiskLevel.LOW: 0,
        RiskLevel.MEDIUM: 1,
        RiskLevel.HIGH: 2,
    }

    final_risk = max(
        [rule_review.risk, llm_review.risk],
        key=lambda risk: severity[risk]
    )

    if rule_review.risk == RiskLevel.HIGH:
        final_action = Action.BLOCK
    elif agent_review["status"] == "incomplete":
        final_action = Action.REVIEW
    elif not verification_result.passed:
        final_action = Action.REVIEW
    elif final_risk == RiskLevel.HIGH:
        final_action = Action.REVIEW
    elif final_risk == RiskLevel.MEDIUM:
        final_action = Action.REVIEW
    else:
        final_action = Action.APPROVE

    findings = rule_review.findings + llm_review.findings

    final_review = ReviewResult(
        risk=final_risk,
        findings=findings,
        action=final_action,
    )

    return {
    "final_review": final_review,
    "effective_action": (
        final_action if final_action != Action.REVIEW else None
    ),
    "human_review_status": (
        "not_required" if final_action != Action.REVIEW else "pending"
    )
}

def route_after_aggregation(state: ReviewState):
    final_review = state["final_review"]

    if final_review is None:
        raise ValueError("Final review is required for routing")

    if final_review.action == Action.REVIEW:
        return "human_review"

    return END

def human_review_node(state: ReviewState):
    final_review = state["final_review"]

    if final_review is None:
        raise ValueError("Final review is required for human approval")

    human_response = interrupt({
        "message": "Human approval required",
        "device": state["device"],
        "risk": final_review.risk.value,
        "findings": [
            finding.model_dump()
            for finding in final_review.findings
        ],
        "proposed_action": final_review.action.value,
    })

    return {
        "human_decision": human_response["decision"],
        "reviewer_note": human_response["reviewer_note"],
    }

def apply_human_decision_node(state: ReviewState):
    decision = state["human_decision"]
    reviewer_note = state["reviewer_note"]

    if decision not in {"approve", "reject"}:
        raise ValueError("Decision must be approve or reject")

    if not reviewer_note or not reviewer_note.strip():
        raise ValueError("Reviewer note is required")

    rule_review = state["rule_review"]

    if rule_review is None:
        raise ValueError("Rule review is required for human decision")

    if rule_review.risk == RiskLevel.HIGH:
        raise ValueError("Rule-engine HIGH risk cannot be overridden")

    if decision == "approve":
        effective_action = Action.APPROVE
    else:
        effective_action = Action.BLOCK

    return {
        "effective_action": effective_action,
        "human_review_status": "approved" if decision == "approve" else "rejected",
    }

builder = StateGraph(ReviewState)

#nodes
builder.add_node("rule_engine", rule_engine_node)
builder.add_node("context_agent", context_agent_node)
builder.add_node("llm_review", llm_review_node)
builder.add_node("verification", verification_node)
builder.add_node("aggregation", aggregation_node)
builder.add_node("human_review", human_review_node)
builder.add_node("apply_human_decision", apply_human_decision_node)

#edges
builder.add_edge(START, "rule_engine")
builder.add_edge("rule_engine", "context_agent")
builder.add_edge("context_agent", "llm_review")
builder.add_edge("llm_review", "verification")
builder.add_edge("verification", "aggregation")
builder.add_conditional_edges(
    "aggregation",
    route_after_aggregation,
    {
        "human_review": "human_review",
        END: END,
    },
)
builder.add_edge("human_review", "apply_human_decision")
builder.add_edge("apply_human_decision", END)

memory = MemorySaver()
config = {
    "configurable": {
        "thread_id": "review-001"
    }
}

graph = builder.compile(checkpointer=memory)

if __name__ == "__main__":
    result = graph.invoke(
        {
            "device": "SW2",
            "diff": dedent("""
                + line vty 0 4
                + transport input telnet
            """).strip(),
        },
        config={
            "configurable": {
                "thread_id": "e2e-highrisk-001"
            }
        }
    )

    print("\nRULE ENGINE REVIEW:")
    print(result["rule_review"])

    print("\nCONTEXT AGENT STATUS:")
    print(result["agent_review"]["status"])

    print("\nLLM REVIEW:")
    print(result["llm_review"])

    print("\nVERIFICATION:")
    print(result["verification_result"])

    print("\nFINAL REVIEW:")
    print(result["final_review"])

    print("\nEFFECTIVE ACTION:")
    print(result.get("effective_action"))

    print("\nHUMAN REVIEW STATUS:")
    print(result.get("human_review_status"))