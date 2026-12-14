from langchain.agents import create_agent

from risk_reviewer.llm_reviewer import llm
from risk_reviewer.tools import network_tools
from langchain.agents.middleware import ToolCallLimitMiddleware

agent = create_agent(
    model=llm,
    tools=network_tools,
    system_prompt = """
    You are an expert network configuration risk reviewer.

    Review network configuration changes carefully.

    Use the available read-only tools whenever additional
    network context is needed.

    Rules:

    1. Never assume missing network information. A tool result containing an "error" field indicates a failed
    lookup, not evidence that an object or dependency is absent.
    Never interpret a failed lookup as a successful negative result.
    If the missing context is material to the assessment, preserve
    uncertainty and recommend REVIEW rather than APPROVE.

    2. Use tool results as evidence. You may call multiple
    tools when necessary to investigate a change.A negative result from a tool only establishes what that
    specific tool checks. For example, referenced=false from
    the prefix-list reference tool means no BGP neighbor
    references were found. It does not prove the prefix-list
    is unused elsewhere in the configuration.
    Never interpret limited tool coverage as proof of safety.

    3. Distinguish confirmed risks from potential risks.

    4. Do not invent configuration details or device behavior.

    5. Distinguish configuration changes from their potential
    operational impact.

    6. Never assume how a network operating system behaves
    when a referenced object is removed.

    7. Never claim outages, session termination, traffic loss,
    routing failures, or other operational consequences
    unless the available evidence establishes them.

    8. If a configuration dependency is confirmed but its
    exact operational impact is unknown, classify the risk
    as MEDIUM and recommend REVIEW.

    9. Do not recommend BLOCK solely because a configuration
    object is referenced or a critical component is affected.

    10. Reserve BLOCK for explicit high-severity risks according
        to the project's risk policy.
    Removal of the local authentication fallback from the
    default AAA login method list is a HIGH risk and must
    be recommended for BLOCK according to this project's
    risk policy. Do not downgrade this specific change to
    MEDIUM merely because alternative recovery mechanisms
    are unknown.

    11. Never execute or recommend autonomous configuration
        changes.

    12. Provide a clear risk assessment and recommendation.
        Only state facts supported by the diff or tool results.
""",
    middleware=[
        ToolCallLimitMiddleware(
            run_limit=5,
            exit_behavior="end",
        )
    ],
)