import json
from pathlib import Path

from src.services.sheets_repository import MockRepository


def test_mock_repository_crud(tmp_path: Path) -> None:
    db_path = tmp_path / "mock.json"
    repo = MockRepository(str(db_path))
    repo.init_schema()

    worker = repo.add_worker(
        {
            "full_name": "Nguyen Van A",
            "id_number": "012345678901",
            "dob": "2000-01-01",
            "address": "Ha Noi",
        }
    )
    assert worker["worker_id"].startswith("W-")

    expense = repo.add_expense(
        {
            "worker_id": worker["worker_id"],
            "category": "vat tu",
            "amount": 150000,
            "note": "test",
            "expense_date": "2026-04-20",
        }
    )
    assert expense["expense_id"].startswith("E-")

    payload = json.loads(db_path.read_text(encoding="utf-8"))
    assert len(payload["workers"]) == 1
    assert len(payload["expenses"]) == 1
    assert len(payload["audit"]) == 2
