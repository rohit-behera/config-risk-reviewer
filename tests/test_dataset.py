import json
from pathlib import Path
from risk_reviewer.schemas import DatasetEntry

DATA = Path(__file__).parent.parent / "data" / "diffs.jsonl"


def load_entries():
    return [
        DatasetEntry(**json.loads(line))
        for line in DATA.read_text().splitlines()
        if line.strip()
    ]


def test_dataset_entries_are_valid():
    assert len(load_entries()) > 0


def test_ids_are_unique():
    ids = [e.id for e in load_entries()]
    assert len(ids) == len(set(ids))