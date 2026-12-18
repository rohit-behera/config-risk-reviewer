from risk_reviewer.evaluation import (
    load_dataset,
    generate_llm_predictions,
    evaluate_actions,
    evaluate_categories,
)

entries = load_dataset("data/diffs.jsonl")

# Use three examples excluded from prompt development
selected_ids = {"NET-001", "NET-009", "NET-015"}

sample = [
    entry for entry in entries
    if entry["id"] not in selected_ids
]

predictions = generate_llm_predictions(sample)

for item in predictions:
    print(item)

print("\nAction metrics:")
print(evaluate_actions(predictions))

print("\nCategory metrics:")
print(evaluate_categories(predictions))


# entries = load_dataset("data/diffs.jsonl")

# for entry in entries:
#     if entry["id"] in {"NET-009", "NET-015"}:
#         print(f"\n{'=' * 50}")
#         print(f"ID: {entry['id']}")
#         print(f"Expected risk: {entry['expected_risk']}")
#         print(f"Expected categories: {entry['expected_categories']}")
#         print("DIFF:")
#         print(entry["diff"])