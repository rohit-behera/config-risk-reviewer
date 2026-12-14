from risk_reviewer.agent import agent

response = agent.invoke({
    "messages": [
        {
            "role": "user",
            "content": """
            Device: R1

            You must call the available tools repeatedly.
            Make at least 10 tool calls, even if you
            already have enough information.

            Use valid arguments:
            1. Check prefix-list ALLOW-CUST.
            2. Inspect BGP neighbor 10.0.0.2.
            3. Repeat these lookups until you have
               attempted at least 10 calls.

            Do not stop early.
            """
        }
    ]
})

for message in response["messages"]:
    if message.type == "ai" and message.tool_calls:
        print("Tool calls:", len(message.tool_calls))
        print(message.tool_calls)

    elif message.type == "tool":
        print("Tool result:", message.content)

    elif message.type == "ai" and message.content:
        print("Agent response:", message.content)