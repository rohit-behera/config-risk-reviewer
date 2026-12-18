from risk_reviewer.evaluation import load_dataset
from risk_reviewer.agent_runner import run_review

entries = load_dataset("data/diffs.jsonl")

selected_ids = {"NET-003", "NET-011"}

sample = [
    entry for entry in entries
    if entry["id"] in selected_ids
]

for entry in sample:
    print("\n" + "=" * 60)
    print(f"EXAMPLE: {entry['id']}")
    print("=" * 60)

    print("EXPECTED RISK:", entry["expected_risk"])
    print("EXPECTED ACTION:", entry["expected_action"])

    result = run_review(
        device=entry["device"],
        diff=entry["diff"],
    )

    print("\nAGENT STATUS:", result["status"])

    for message in result["messages"]:
        if message.type == "tool":
            print("\nTOOL RESULT:", message.content)

        elif message.type == "ai" and message.content:
            print("\nAGENT RESPONSE:", message.content)