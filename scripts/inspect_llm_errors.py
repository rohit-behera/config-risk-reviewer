from risk_reviewer.evaluation import load_dataset

entries = load_dataset("data/diffs.jsonl")

error_ids = {
    "NET-003", "NET-004", "NET-005",
    "NET-006", "NET-007", "NET-008",
    "NET-010", "NET-011", "NET-012",
    "NET-013", "NET-014", "NET-016",
    "NET-019", "NET-020",
}

for entry in entries:
    if entry["id"] in error_ids:
        print("\n" + "=" * 60)
        print(f"ID: {entry['id']}")
        print(f"Expected risk: {entry['expected_risk']}")
        print(f"Expected action: {entry['expected_action']}")
        print(f"Expected categories: {entry['expected_categories']}")
        print("DIFF:")
        print(entry["diff"])