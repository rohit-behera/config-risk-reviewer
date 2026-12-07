from risk_reviewer.evaluation import load_dataset
from risk_reviewer.evaluation import generate_predictions, evaluate_actions, evaluate_categories


def test_load_dataset():
    entries = load_dataset("data/diffs.jsonl")

    assert len(entries) == 20
    assert entries[0]["id"] == "NET-001"


def test_generate_predictions_for_all_entries():
    entries = load_dataset("data/diffs.jsonl")

    predictions = generate_predictions(entries)

    assert len(predictions) == 20


def test_telnet_change_is_predicted_as_high_risk():
    entries = load_dataset("data/diffs.jsonl")

    predictions = generate_predictions(entries)

    result = next(
        item for item in predictions
        if item["id"] == "NET-004"
    )

    assert result["predicted_risk"] == "high"
    assert result["predicted_action"] == "block"


def test_evaluate_actions():
    entries = load_dataset("data/diffs.jsonl")
    predictions = generate_predictions(entries)

    metrics = evaluate_actions(predictions)

    assert 0 <= metrics["accuracy"] <= 1
    assert sum(
        sum(row)
        for row in metrics["confusion_matrix"]["matrix"]
    ) == 20

    assert "macro avg" in metrics["classification_report"]
    assert "block" in metrics["classification_report"]


def test_evaluate_categories():
    entries = load_dataset("data/diffs.jsonl")
    predictions = generate_predictions(entries)

    report = evaluate_categories(predictions)

    assert "micro avg" in report
    assert "macro avg" in report

