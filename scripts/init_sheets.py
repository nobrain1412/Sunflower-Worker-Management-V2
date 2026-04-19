from src.config import settings
from src.services.sheets_repository import GoogleSheetsRepository


def main() -> None:
    repo = GoogleSheetsRepository(
        spreadsheet_id=settings.spreadsheet_id,
        service_account_file=settings.service_account_file,
        service_account_json=settings.service_account_json,
    )
    repo.init_schema()
    print("Google Sheets schema initialized successfully.")


if __name__ == "__main__":
    main()
