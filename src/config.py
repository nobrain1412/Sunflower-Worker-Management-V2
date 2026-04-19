import os
from dataclasses import dataclass
from typing import NamedTuple
from dotenv import load_dotenv


load_dotenv()

try:
    import streamlit as _st
except Exception:  # pragma: no cover
    _st = None


def _get_setting(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value not in (None, ""):
        return value
    if _st is None:
        return default
    try:
        if name in _st.secrets:
            return str(_st.secrets[name])
    except Exception:
        return default
    return default


def _as_bool(value: str, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


class AppUser(NamedTuple):
    username: str
    password: str
    role: str


def _parse_app_users(value: str) -> tuple[AppUser, ...]:
    """
    APP_USERS format:
    username:password:role;username2:password2:role2
    """
    if not value.strip():
        return ()

    users: list[AppUser] = []
    for item in value.split(";"):
        segment = item.strip()
        if not segment:
            continue
        parts = [part.strip() for part in segment.split(":")]
        if len(parts) != 3:
            continue
        username, password, role = parts
        if username and password and role:
            users.append(AppUser(username=username, password=password, role=role.lower()))
    return tuple(users)


@dataclass(frozen=True)
class Settings:
    app_name: str = _get_setting("APP_NAME", "SWM HR Manager")
    app_env: str = _get_setting("APP_ENV", "dev")
    streamlit_password: str = _get_setting("STREAMLIT_PASSWORD", "")
    app_users: tuple[AppUser, ...] = _parse_app_users(_get_setting("APP_USERS", ""))
    sheets_mode: str = _get_setting("SHEETS_MODE", "mock")
    mock_db_path: str = _get_setting("MOCK_DB_PATH", "data/mock_db.json")

    spreadsheet_id: str = _get_setting("GOOGLE_SHEETS_SPREADSHEET_ID", "")
    service_account_file: str = _get_setting("GOOGLE_SERVICE_ACCOUNT_FILE", "")
    service_account_json: str = _get_setting("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    workers_sheet_name: str = _get_setting("WORKERS_SHEET_NAME", "Workers")
    expenses_sheet_name: str = _get_setting("EXPENSES_SHEET_NAME", "Expenses")
    audit_sheet_name: str = _get_setting("AUDIT_SHEET_NAME", "AuditLog")

    ocr_enabled: bool = _as_bool(_get_setting("OCR_ENABLED", "true"), default=True)
    ocr_langs: tuple[str, ...] = tuple(
        lang.strip() for lang in _get_setting("OCR_LANGS", "vi,en").split(",") if lang.strip()
    )

    telegram_bot_token: str = _get_setting("TELEGRAM_BOT_TOKEN", "")
    telegram_allowed_user_ids: tuple[int, ...] = tuple(
        int(item.strip())
        for item in _get_setting("TELEGRAM_ALLOWED_USER_IDS", "").split(",")
        if item.strip().isdigit()
    )


settings = Settings()
