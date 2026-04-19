# Streamlit Cloud deploy checklist

## 1) Source code
- Push latest code to GitHub repository.
- Confirm these files exist:
  - `app.py`
  - `requirements.txt`
  - `runtime.txt`
  - `.streamlit/config.toml`
  - `packages.txt`
  - Note: `packages.txt` currently only contains `libgl1` to avoid apt dependency conflict.

## 2) Streamlit app settings
- Main file path: `app.py`
- Python version: from `runtime.txt` (`python-3.11`)

## 3) Secrets to set in Streamlit Cloud
- `APP_USERS`
- `SHEETS_MODE="google"`
- `GOOGLE_SHEETS_SPREADSHEET_ID`
- `GOOGLE_SERVICE_ACCOUNT_JSON`
- Optional:
  - `APP_NAME`
  - `OCR_ENABLED="false"` (recommended for first deploy)
  - `OCR_LANGS`
  - `WORKERS_SHEET_NAME`, `EXPENSES_SHEET_NAME`, `AUDIT_SHEET_NAME`

## 4) Google service account permissions
- Share target Google Sheet with service account email as Editor.
- Run app and verify sheets are auto-created or initialized.

## 5) Post-deploy smoke tests
- Login with each role (`admin`, `hr`, `accountant`, `viewer`) and verify permissions.
- Create a worker from web UI.
- Create an expense from web UI.
- Filter expenses and export CSV/Excel.
- If OCR enabled, upload a sample CCCD image and confirm extraction + manual edit/save flow.
