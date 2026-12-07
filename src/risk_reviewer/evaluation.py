import json
from pathlib import Path
from risk_reviewer.rules import review_config
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics import classification_report


def load_dataset(path: str) -> list[dict]:
    entries = []

    with open(path, 'r', encoding='utf-8') as file:
        for line in file:
            if line.strip():
                entries.append(json.loads(line))
        
    
    return entries


def generate_predictions(entries: list[dict]) -> list[dict]:
    predictions = []

    for entry in entries:
        result = review_config(entry['diff'])

        predicted_categories = [
            finding.category.value
            for finding in result.findings
        ]


        if not predicted_categories:
            predicted_categories = ["benign"]

        
        predictions.append(
            {
                "id": entry["id"],
            "expected_risk": entry["expected_risk"],
            "predicted_risk": result.risk.value,
            "expected_action": entry["expected_action"],
            "predicted_action": result.action.value,
            "expected_categories": entry["expected_categories"],
            "predicted_categories": predicted_categories,
            }
        )

    
    return predictions


def evaluate_actions(predictions: list[dict]) -> dict:
    y_true = [
        item["expected_action"]
        for item in predictions
    ]

    y_pred = [
        item["predicted_action"]
        for item in predictions
    ]

    labels = ["approve", "review", "block"]

    accuracy = accuracy_score(y_true, y_pred)

    report = classification_report(
        y_true,
        y_pred,
        labels=labels,
        output_dict=True,
        zero_division=0,
    )

    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=labels,
    )

    return {
        "accuracy": accuracy,
        "classification_report": report,
        "confusion_matrix": {
            "labels": labels,
            "matrix": matrix.tolist(),
        },
    }


def find_action_mismatches(predictions: list[dict]) -> list[dict]:
    mismatches = []

    for item in predictions:
        if item["expected_action"] != item["predicted_action"]:
            mismatches.append({
                "id": item["id"],
                "expected": item["expected_action"],
                "predicted": item["predicted_action"],
                "expected_categories": item["expected_categories"],
                "predicted_categories": item["predicted_categories"],
            })

    return mismatches


def save_evaluation_report(
    predictions: list[dict],
    metrics: dict,
    path: str = "reports/baseline_v1.json",
) -> None:

    Path(path).parent.mkdir(parents=True, exist_ok=True)

    report = {
        "total_samples": len(predictions),
        "predictions": predictions,
        "metrics": metrics,
    }

    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    
    category_metrics = evaluate_categories(predictions)

    save_evaluation_report(
        predictions,
        {
            "actions": metrics,
            "categories": category_metrics,
        },
    )



def evaluate_categories(predictions: list[dict]) -> dict:
    expected = [
        item["expected_categories"]
        for item in predictions
    ]

    predicted = [
        item["predicted_categories"]
        for item in predictions
    ]

    mlb = MultiLabelBinarizer()
    y_true = mlb.fit_transform(expected)
    y_pred = mlb.transform(predicted)


    return classification_report(
        y_true,
        y_pred,
        target_names=mlb.classes_,
        output_dict=True,
        zero_division=0,
    )

