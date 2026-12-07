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


        Evidence and uncertainty rules:
        1. Base findings only on evidence present in the supplied diff.
        2. Do not assume a configuration or security control is absent
        merely because it is not shown in the diff.
        3. If additional configuration context is needed, explicitly
        state what cannot be verified.
        4. Do not invent findings to fill gaps in available evidence.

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
        """
    ),
])

# Combine prompt and model
review_chain = prompt | structured_llm


def review_with_llm(config_diff: ConfigDiff):
    response = review_chain.invoke({
        "device": config_diff.device,
        "diff": config_diff.diff,
    })

    return response