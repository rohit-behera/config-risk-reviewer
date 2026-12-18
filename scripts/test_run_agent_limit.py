"""Manual integration test for agent tool-call exhaustion.

Requires a working Gemini API connection.
"""
from risk_reviewer.agent_runner import run_review

result = run_review(
    device="R1",
    diff="- ip prefix-list ALLOW-CUST",
    review_instruction="""
    You must call the available tools repeatedly.
    Make at least 10 tool calls, even if you already
    have enough information.

    Alternate between:
    1. Check prefix-list ALLOW-CUST.
    2. Inspect BGP neighbor 10.0.0.2.

    Do not stop early.
    """
)

print("Review status:", result["status"])
print("Reason:", result["reason"])

assert result["status"] == "incomplete", (
    "Expected incomplete status when tool limit is reached"
)

print("PASS: Wrapper correctly detects tool-call exhaustion.")