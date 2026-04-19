from __future__ import annotations

import logging
from datetime import date
from datetime import datetime

from telegram import Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from src.config import settings
from src.services.sheets_repository import create_repository
from src.services.validators import is_valid_id_number, normalize_spaces, parse_amount_text, parse_date_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

repo = create_repository()

(
    WORKER_NAME,
    WORKER_ID,
    WORKER_DOB,
    WORKER_ADDRESS,
    EXPENSE_WORKER_ID,
    EXPENSE_CATEGORY,
    EXPENSE_AMOUNT,
    EXPENSE_NOTE,
    EXPENSE_DATE,
) = range(9)


def _is_allowed(user_id: int) -> bool:
    allowlist = settings.telegram_allowed_user_ids
    return not allowlist or user_id in allowlist


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_allowed(update.effective_user.id):
        await update.message.reply_text("Ban khong co quyen su dung bot nay.")
        return
    await update.message.reply_text(
        "Lenh ho tro:\n/add_worker\n/add_expense\n/cancel"
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Da huy thao tac hien tai.")
    context.user_data.clear()
    return ConversationHandler.END


async def add_worker_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_allowed(update.effective_user.id):
        await update.message.reply_text("Ban khong co quyen su dung bot nay.")
        return ConversationHandler.END
    await update.message.reply_text("Nhap ho va ten cong nhan:")
    return WORKER_NAME


async def add_worker_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    full_name = normalize_spaces(update.message.text)
    if not full_name:
        await update.message.reply_text("Ho ten khong duoc de trong. Nhap lai:")
        return WORKER_NAME
    context.user_data["full_name"] = full_name
    await update.message.reply_text("Nhap so CCCD:")
    return WORKER_ID


async def add_worker_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    id_number = normalize_spaces(update.message.text)
    if not is_valid_id_number(id_number):
        await update.message.reply_text("So CCCD phai gom dung 12 chu so. Nhap lai:")
        return WORKER_ID
    context.user_data["id_number"] = id_number
    await update.message.reply_text("Nhap ngay sinh (dd/mm/yyyy):")
    return WORKER_DOB


async def add_worker_dob(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    dob = parse_date_text(update.message.text)
    if dob is None:
        await update.message.reply_text("Ngay sinh khong hop le. Dinh dang dd/mm/yyyy hoac yyyy-mm-dd.")
        return WORKER_DOB
    context.user_data["dob"] = dob
    await update.message.reply_text("Nhap dia chi:")
    return WORKER_ADDRESS


async def add_worker_address(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["address"] = normalize_spaces(update.message.text)
    payload = {
        "full_name": context.user_data.get("full_name", ""),
        "id_number": context.user_data.get("id_number", ""),
        "dob": context.user_data.get("dob", ""),
        "address": context.user_data.get("address", ""),
    }
    created = repo.add_worker(payload, source="telegram")
    await update.message.reply_text(f"Da tao cong nhan: {created['worker_id']}")
    context.user_data.clear()
    return ConversationHandler.END


async def add_expense_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not _is_allowed(update.effective_user.id):
        await update.message.reply_text("Ban khong co quyen su dung bot nay.")
        return ConversationHandler.END
    await update.message.reply_text("Nhap worker_id (vd: W-00001):")
    return EXPENSE_WORKER_ID


async def add_expense_worker_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    worker_id = normalize_spaces(update.message.text)
    workers = repo.list_workers()
    valid_ids = {item.get("worker_id", "") for item in workers}
    if worker_id not in valid_ids:
        await update.message.reply_text("Worker ID khong ton tai. Nhap lai theo dang W-00001:")
        return EXPENSE_WORKER_ID
    context.user_data["worker_id"] = worker_id
    await update.message.reply_text("Nhap danh muc chi tieu:")
    return EXPENSE_CATEGORY


async def add_expense_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    category = normalize_spaces(update.message.text)
    if not category:
        await update.message.reply_text("Danh muc khong duoc de trong. Nhap lai:")
        return EXPENSE_CATEGORY
    context.user_data["category"] = category
    await update.message.reply_text("Nhap so tien:")
    return EXPENSE_AMOUNT


async def add_expense_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    amount = parse_amount_text(update.message.text)
    if amount is None:
        await update.message.reply_text("So tien khong hop le. Vui long nhap lai (vd: 150000):")
        return EXPENSE_AMOUNT
    context.user_data["amount"] = amount
    await update.message.reply_text("Nhap ghi chu (hoac '-' de bo qua):")
    return EXPENSE_NOTE


async def add_expense_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    note = normalize_spaces(update.message.text)
    context.user_data["note"] = "" if note == "-" else note
    await update.message.reply_text("Nhap ngay chi (yyyy-mm-dd) hoac '-' de lay hom nay:")
    return EXPENSE_DATE


async def add_expense_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    input_date = update.message.text.strip()
    if input_date == "-":
        expense_date = date.today().strftime("%Y-%m-%d")
    else:
        parsed = parse_date_text(input_date)
        if parsed is None:
            try:
                parsed = datetime.strptime(input_date, "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                parsed = None
        if parsed is None:
            await update.message.reply_text("Ngay chi khong hop le. Nhap yyyy-mm-dd hoac '-'.")
            return EXPENSE_DATE
        expense_date = parsed
    payload = {
        "worker_id": context.user_data.get("worker_id", ""),
        "category": context.user_data.get("category", ""),
        "amount": context.user_data.get("amount", 0),
        "note": context.user_data.get("note", ""),
        "expense_date": expense_date,
    }
    created = repo.add_expense(payload, source="telegram")
    await update.message.reply_text(f"Da tao chi tieu: {created['expense_id']}")
    context.user_data.clear()
    return ConversationHandler.END


def build_application() -> Application:
    if not settings.telegram_bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN is required to run bot.")

    app = ApplicationBuilder().token(settings.telegram_bot_token).build()

    worker_conv = ConversationHandler(
        entry_points=[CommandHandler("add_worker", add_worker_start)],
        states={
            WORKER_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_worker_name)],
            WORKER_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_worker_id)],
            WORKER_DOB: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_worker_dob)],
            WORKER_ADDRESS: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_worker_address)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    expense_conv = ConversationHandler(
        entry_points=[CommandHandler("add_expense", add_expense_start)],
        states={
            EXPENSE_WORKER_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_expense_worker_id)],
            EXPENSE_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_expense_category)],
            EXPENSE_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_expense_amount)],
            EXPENSE_NOTE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_expense_note)],
            EXPENSE_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_expense_date)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(worker_conv)
    app.add_handler(expense_conv)
    app.add_handler(CommandHandler("cancel", cancel))

    return app


def main() -> None:
    app = build_application()
    logger.info("Telegram bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
