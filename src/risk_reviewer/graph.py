from typing import TypedDict

from risk_reviewer.schemas import ReviewResult, RiskLevel, Action
from risk_reviewer.schemas import ConfigDiff
from risk_reviewer.rules import review_config
from risk_reviewer.llm_reviewer import review_with_llm
from risk_reviewer.agent_runner import run_review
from langgraph.graph import StateGraph, START, END
from textwrap import dedent

class ReviewState(TypedDict):
    device: str
    diff: str
    rule_review: ReviewResult | None
    llm_review: ReviewResult | None
    agent_review: dict | None
    final_review: ReviewResult | None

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

def aggregation_node(state: ReviewState):
    rule_review = state["rule_review"]
    llm_review = state["llm_review"]

    if rule_review is None or llm_review is None:
        raise ValueError("Both reviews are required for aggregation")
    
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

    return {"final_review": final_review}


builder = StateGraph(ReviewState)

#nodes
builder.add_node("rule_engine", rule_engine_node)
builder.add_node("context_agent", context_agent_node)
builder.add_node("llm_review", llm_review_node)
builder.add_node("aggregation", aggregation_node)

#edges
builder.add_edge(START, "rule_engine")
builder.add_edge("rule_engine", "context_agent")
builder.add_edge("context_agent", "llm_review")
builder.add_edge("llm_review", "aggregation")
builder.add_edge("aggregation", END)

graph = builder.compile()

if __name__ == "__main__":
    result = graph.invoke({
        "device": "R1",
        "diff" : dedent("""
        - ip prefix-list ALLOW-CUST seq 10 permit 10.1.0.0/16
        """).strip(),
        "rule_review": None,
        "llm_review": None,
        "agent_review": None,
        "final_review": None
    })

    print("\nRULE ENGINE REVIEW:")
    print(result["rule_review"])

    print("\nCONTEXT INVESTIGATION:")
    print("Status:", result["agent_review"]["status"])
    print("Reason:", result["agent_review"]["reason"])

    for message in result["agent_review"]["messages"]:
        if message.type == "tool":
            print(f"{message.name}: {message.content}")

    print("\nLLM REVIEW:")
    print(result["llm_review"])

    print("\nFINAL REVIEW:")
    print(result["final_review"])
    # print("\nRULE REVIEW:")
    # print(result["rule_review"].model_dump())

    # print("\nLLM REVIEW:")
    # print(result["llm_review"].model_dump())

    # print("\nFINAL REVIEW:")
    # print(result["final_review"].model_dump())
