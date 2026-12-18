
from risk_reviewer.agent import agent


def run_review(device: str, diff: str, review_instruction: str | None = None,):
    instruction = review_instruction or """
Review the configuration diff carefully.

Identify the changes and determine whether additional
network context is required.

Use the relevant read-only tools when necessary.
Do not assume missing information.

Provide:
1. Risk level: LOW, MEDIUM, or HIGH.
2. Findings and their supporting evidence.
3. Any uncertainty or missing context.
4. Recommended action: APPROVE, REVIEW, or BLOCK.
"""

    response = agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": f"""
                Device: {device}

                Configuration diff:
                {diff}

                {instruction}
                """
            }
        ]
    })

    messages = response["messages"]

    # Detect whether the middleware stopped tool execution.
    tool_limit_reached = any(
        message.type == "tool"
        and "Tool call limit exceeded" in str(message.content)
        for message in messages
    )

    # Also check the agent's final response.
    if not tool_limit_reached:
        tool_limit_reached = any(
            message.type == "ai"
            and "Tool call limit reached" in str(message.content)
            for message in messages
        )

    return {
        "status": "incomplete" if tool_limit_reached else "finished",
        "reason": (
            "Tool call limit reached. Assessment may be incomplete."
            if tool_limit_reached
            else None
        ),
        "messages": messages,
    }


if __name__ == "__main__":
    result = run_review(
        device="R1",
        diff="""
        - no ip prefix-list ALLOW-CUST
        - neighbor 10.0.0.2 remote-as 65002
        """
    )

    print("\nREVIEW STATUS:", result["status"])

    if result["reason"]:
        print("WARNING:", result["reason"])

    print("\nAGENT CONVERSATION:\n")

    for message in result["messages"]:
        print(f"\n{message.type.upper()}:")

        if message.content:
            print(message.content)

        if message.type == "ai" and message.tool_calls:
            print("Tool calls:", message.tool_calls)
