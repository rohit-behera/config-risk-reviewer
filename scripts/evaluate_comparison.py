from risk_reviewer.evaluation import (
    load_dataset,
    generate_predictions,
    generate_llm_predictions,
    evaluate_actions,
    evaluate_risks,
    evaluate_categories,
)

entries = load_dataset("data/diffs.jsonl")

excluded_ids = {"NET-001", "NET-009", "NET-015"}

sample = [
    entry for entry in entries
    if entry["id"] not in excluded_ids
]

# Evaluate both reviewers on the same examples.
rule_predictions = generate_predictions(sample)
llm_predictions = generate_llm_predictions(sample)


def print_metrics(name, predictions):
    print(f"\n{'=' * 50}")
    print(name)
    print(f"{'=' * 50}")

    print("\nACTION METRICS")
    print(evaluate_actions(predictions))

    print("\nRISK METRICS")
    print(evaluate_risks(predictions))

    print("\nCATEGORY METRICS")
    print(evaluate_categories(predictions))


print_metrics("RULE ENGINE", rule_predictions)
print_metrics("STANDALONE LLM", llm_predictions)

print("\nLLM ACTION MISMATCHES")

for item in llm_predictions:
    if item["expected_action"] != item["predicted_action"]:
        print({
            "id": item["id"],
            "expected": item["expected_action"],
            "predicted": item["predicted_action"],
            "expected_risk": item["expected_risk"],
            "predicted_risk": item["predicted_risk"],
            "expected_categories": item["expected_categories"],
            "predicted_categories": item["predicted_categories"],
        })
