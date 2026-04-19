from __future__ import annotations

import json
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

import gspread

from src.config import settings

WORKERS_HEADERS = [
    "worker_id",
    "full_name",
    "id_number",
    "dob",
    "address",
    "created_at",
    "updated_at",
    "source",
]

EXPENSES_HEADERS = [
    "expense_id",
    "worker_id",
    "category",
    "amount",
    "note",
    "expense_date",
    "created_at",
    "source",
]

AUDIT_HEADERS = ["event_time", "event_type", "payload", "source"]


def _utc_now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


class BaseRepository(ABC):
    @abstractmethod
    def init_schema(self) -> None:
        pass

    @abstractmethod
    def add_worker(self, worker: dict[str, Any], source: str = "web") -> dict[str, Any]:
        pass

    @abstractmethod
    def list_workers(self) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def add_expense(self, expense: dict[str, Any], source: str = "web") -> dict[str, Any]:
        pass

    @abstractmethod
    def list_expenses(self) -> list[dict[str, Any]]:
        pass


class MockRepository(BaseRepository):
    def __init__(self, db_path: str) -> None:
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({"workers": [], "expenses": [], "audit": []})

    def _read(self) -> dict[str, list[dict[str, Any]]]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, payload: dict[str, list[dict[str, Any]]]) -> None:
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _next_id(self, prefix: str, current_ids: list[str]) -> str:
        seq = 1
        if current_ids:
            seq = max(int(x.split("-")[-1]) for x in current_ids) + 1
        return f"{prefix}-{seq:05d}"

    def init_schema(self) -> None:
        payload = self._read()
        payload.setdefault("workers", [])
        payload.setdefault("expenses", [])
        payload.setdefault("audit", [])
        self._write(payload)

    def add_worker(self, worker: dict[str, Any], source: str = "web") -> dict[str, Any]:
        payload = self._read()
        worker_id = self._next_id("W", [x["worker_id"] for x in payload["workers"]])
        now = _utc_now_iso()
        row = {
            "worker_id": worker_id,
            "full_name": worker.get("full_name", "").strip(),
            "id_number": worker.get("id_number", "").strip(),
            "dob": worker.get("dob", "").strip(),
            "address": worker.get("address", "").strip(),
            "created_at": now,
            "updated_at": now,
            "source": source,
        }
        payload["workers"].append(row)
        payload["audit"].append(
            {"event_time": now, "event_type": "worker_created", "payload": row, "source": source}
        )
        self._write(payload)
        return row

    def list_workers(self) -> list[dict[str, Any]]:
        return self._read()["workers"]

    def add_expense(self, expense: dict[str, Any], source: str = "web") -> dict[str, Any]:
        payload = self._read()
        expense_id = self._next_id("E", [x["expense_id"] for x in payload["expenses"]])
        now = _utc_now_iso()
        row = {
            "expense_id": expense_id,
            "worker_id": expense.get("worker_id", "").strip(),
            "category": expense.get("category", "").strip(),
            "amount": float(expense.get("amount", 0)),
            "note": expense.get("note", "").strip(),
            "expense_date": expense.get("expense_date", "").strip() or now[:10],
            "created_at": now,
            "source": source,
        }
        payload["expenses"].append(row)
        payload["audit"].append(
            {"event_time": now, "event_type": "expense_created", "payload": row, "source": source}
        )
        self._write(payload)
        return row

    def list_expenses(self) -> list[dict[str, Any]]:
        return self._read()["expenses"]


class GoogleSheetsRepository(BaseRepository):
    def __init__(self, spreadsheet_id: str, service_account_file: str = "", service_account_json: str = "") -> None:
        if not spreadsheet_id:
            raise ValueError("GOOGLE_SHEETS_SPREADSHEET_ID is required in google mode.")
        if service_account_json:
            try:
                info = json.loads(service_account_json)
            except json.JSONDecodeError as exc:
                raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON is not a valid JSON string.") from exc
            self.client = gspread.service_account_from_dict(info)
        elif service_account_file:
            self.client = gspread.service_account(filename=service_account_file)
        else:
            raise ValueError("GOOGLE_SERVICE_ACCOUNT_FILE or GOOGLE_SERVICE_ACCOUNT_JSON is required.")
        self.spreadsheet = self.client.open_by_key(spreadsheet_id)

    def _get_or_create_worksheet(self, title: str, rows: int = 1000, cols: int = 20):
        try:
            return self.spreadsheet.worksheet(title)
        except gspread.WorksheetNotFound:
            return self.spreadsheet.add_worksheet(title=title, rows=rows, cols=cols)

    @staticmethod
    def _ensure_headers(ws, headers: list[str]) -> None:
        existing = ws.row_values(1)
        if existing != headers:
            ws.update("A1", [headers])

    @staticmethod
    def _to_dicts(headers: list[str], rows: list[list[str]]) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for row in rows:
            if not any(str(x).strip() for x in row):
                continue
            normalized = row + [""] * (len(headers) - len(row))
            items.append({headers[i]: normalized[i] for i in range(len(headers))})
        return items

    def init_schema(self) -> None:
        workers_ws = self._get_or_create_worksheet(settings.workers_sheet_name)
        expenses_ws = self._get_or_create_worksheet(settings.expenses_sheet_name)
        audit_ws = self._get_or_create_worksheet(settings.audit_sheet_name)
        self._ensure_headers(workers_ws, WORKERS_HEADERS)
        self._ensure_headers(expenses_ws, EXPENSES_HEADERS)
        self._ensure_headers(audit_ws, AUDIT_HEADERS)

    def _next_seq(self, ws, prefix: str) -> str:
        col_values = ws.col_values(1)[1:]
        if not col_values:
            return f"{prefix}-00001"
        seq = max(int(item.split("-")[-1]) for item in col_values if "-" in item)
        return f"{prefix}-{seq + 1:05d}"

    def _append_audit(self, event_type: str, payload: dict[str, Any], source: str) -> None:
        audit_ws = self._get_or_create_worksheet(settings.audit_sheet_name)
        self._ensure_headers(audit_ws, AUDIT_HEADERS)
        audit_ws.append_row([_utc_now_iso(), event_type, json.dumps(payload, ensure_ascii=False), source])

    def add_worker(self, worker: dict[str, Any], source: str = "web") -> dict[str, Any]:
        ws = self._get_or_create_worksheet(settings.workers_sheet_name)
        self._ensure_headers(ws, WORKERS_HEADERS)
        now = _utc_now_iso()
        row = {
            "worker_id": self._next_seq(ws, "W"),
            "full_name": worker.get("full_name", "").strip(),
            "id_number": worker.get("id_number", "").strip(),
            "dob": worker.get("dob", "").strip(),
            "address": worker.get("address", "").strip(),
            "created_at": now,
            "updated_at": now,
            "source": source,
        }
        ws.append_row([row[h] for h in WORKERS_HEADERS])
        self._append_audit("worker_created", row, source)
        return row

    def list_workers(self) -> list[dict[str, Any]]:
        ws = self._get_or_create_worksheet(settings.workers_sheet_name)
        self._ensure_headers(ws, WORKERS_HEADERS)
        rows = ws.get_all_values()[1:]
        return self._to_dicts(WORKERS_HEADERS, rows)

    def add_expense(self, expense: dict[str, Any], source: str = "web") -> dict[str, Any]:
        ws = self._get_or_create_worksheet(settings.expenses_sheet_name)
        self._ensure_headers(ws, EXPENSES_HEADERS)
        now = _utc_now_iso()
        row = {
            "expense_id": self._next_seq(ws, "E"),
            "worker_id": expense.get("worker_id", "").strip(),
            "category": expense.get("category", "").strip(),
            "amount": str(expense.get("amount", 0)).strip(),
            "note": expense.get("note", "").strip(),
            "expense_date": expense.get("expense_date", "").strip() or now[:10],
            "created_at": now,
            "source": source,
        }
        ws.append_row([row[h] for h in EXPENSES_HEADERS])
        self._append_audit("expense_created", row, source)
        return row

    def list_expenses(self) -> list[dict[str, Any]]:
        ws = self._get_or_create_worksheet(settings.expenses_sheet_name)
        self._ensure_headers(ws, EXPENSES_HEADERS)
        rows = ws.get_all_values()[1:]
        return self._to_dicts(EXPENSES_HEADERS, rows)


def create_repository() -> BaseRepository:
    mode = settings.sheets_mode.strip().lower()
    if mode == "google":
        repo = GoogleSheetsRepository(
            settings.spreadsheet_id,
            service_account_file=settings.service_account_file,
            service_account_json=settings.service_account_json,
        )
    else:
        repo = MockRepository(settings.mock_db_path)
    repo.init_schema()
    return repo
