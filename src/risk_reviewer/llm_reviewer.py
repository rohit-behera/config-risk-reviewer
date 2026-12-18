import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from risk_reviewer.schemas import ConfigDiff, ReviewResult

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
)

structured_llm = llm.with_structured_output(ReviewResult)
# Stable instructions
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are an expert network configuration risk reviewer.

        Analyse the network configuration diff provided by the user.

        Identify risks related to:
        - Management plane exposure
        - Routing protocol changes
        - Route filtering
        - Interface changes
        - Authentication changes
        - Security hygiene
        - Layer 2 changes
        - Infrastructure services

        For every finding:
        1. Identify the risk category.
        2. Assign low, medium or high severity.
        3. Explain why the change is risky.
        4. Cite the exact configuration lines supporting your finding.

        Recommend one action:
        - approve
        - review
        - block

        Do not invent configuration lines.
        Do not assume missing network context.
        If insufficient information is available,
        explicitly mention the uncertainty.

        Respond with clear, structured sections:
        Overall Risk:
        Recommended Action:
        Findings:
        Explanation:
        Evidence:

        When network context confirms a dependency:
        - Explicitly acknowledge the confirmed dependency.
        - Identify the exact device or neighbor involved when provided.
        - Distinguish confirmed references from unverified additional references.
        - Do not claim that the operational impact is confirmed unless
        the supplied evidence establishes it.

        Risk calibration for network dependencies:
        - A confirmed dependency does not automatically imply HIGH risk.
        - Do not classify a change as HIGH solely because a
        prefix-list, interface, or AAA configuration is referenced.
        - For prefix-list changes, distinguish between removing
        permitted prefixes and expanding permitted prefixes.
        - Do not claim route leakage, traffic loss, or routing failure
        unless the supplied evidence establishes that outcome.
        - When a dependency is confirmed but its operational impact
        is not established, prefer MEDIUM / REVIEW.
        - Reserve HIGH for explicitly established serious security
        exposure or removal of critical security controls.

        Evidence and uncertainty rules:
        - Use both the configuration diff and explicitly supplied network context evidence.
        - Cite only exact lines from the configuration diff in cited_lines.
        - Use context evidence to establish dependencies and explain their significance.
        - Treat tool errors, incomplete investigations, and limited tool coverage as uncertainty—not proof that a dependency is absent.
        - If no tools were called, do not assume the network context was verified.
        - Do not invent configuration details or claim operational impact without evidence.

        Category definitions:
        - infrastructure_services_change:
        Logging, syslog, NTP, DNS and other infrastructure services.
        - security_hygiene:
        Weak credentials, insecure protocols and security hardening.
        - routing_protocol_change:
        Changes to BGP, OSPF, EIGRP and other routing protocols.
        - route_filtering_loosened:
        Explicit removal, weakening or bypassing of route-filtering controls.
        """
    ),
    (
        "human",
        """
        Device: {device}

        Configuration Diff:
        {diff}

        Network Context Investigation:
        {context}
        """
    ),
])

# Combine prompt and model
review_chain = prompt | structured_llm


def review_with_llm(config_diff: ConfigDiff, context: str = ""):
    response = review_chain.invoke({
        "device": config_diff.device,
        "diff": config_diff.diff,
        "context": context,
    })
    return response