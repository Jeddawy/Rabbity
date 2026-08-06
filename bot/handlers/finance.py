from datetime import date, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from database import get_db, LedgerEntry, LedgerType, LedgerCategory
from bot.i18n import t
from bot.handlers.rabbits import get_user_farm

# State constants — offset 200
INC_AMOUNT, INC_CATEGORY, INC_DESC = 200, 201, 202
EXP_AMOUNT, EXP_CATEGORY, EXP_DESC = 203, 204, 205


# ── Menu ───────────────────────────────────────────────────────────────

async def finance_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [InlineKeyboardButton(t(uid, "btn_add_income"), callback_data="finance_income")],
        [InlineKeyboardButton(t(uid, "btn_add_expense"), callback_data="finance_expense")],
        [InlineKeyboardButton(t(uid, "btn_financial_summary"), callback_data="finance_summary")],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    msg = t(uid, "finance_menu")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


# ── Helpers ────────────────────────────────────────────────────────────

async def _cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data.clear()
    await update.message.reply_text(t(uid, "operation_cancelled"))
    return ConversationHandler.END


def _income_category_keyboard(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(uid, "btn_sales"), callback_data="cat_sales")],
        [InlineKeyboardButton(t(uid, "btn_other"), callback_data="cat_other")],
    ])


def _expense_category_keyboard(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(t(uid, "btn_feed"), callback_data="cat_feed"),
            InlineKeyboardButton(t(uid, "btn_medicine"), callback_data="cat_medicine"),
        ],
        [
            InlineKeyboardButton(t(uid, "btn_utility"), callback_data="cat_utility"),
            InlineKeyboardButton(t(uid, "btn_labor"), callback_data="cat_labor"),
        ],
        [
            InlineKeyboardButton(t(uid, "btn_equipment"), callback_data="cat_equipment"),
            InlineKeyboardButton(t(uid, "btn_other"), callback_data="cat_other"),
        ],
    ])


_CATEGORY_MAP = {
    "cat_feed": LedgerCategory.feed,
    "cat_medicine": LedgerCategory.medicine,
    "cat_sales": LedgerCategory.sales,
    "cat_utility": LedgerCategory.utility,
    "cat_labor": LedgerCategory.labor,
    "cat_equipment": LedgerCategory.equipment,
    "cat_other": LedgerCategory.other,
}


# ── Income ConversationHandler ─────────────────────────────────────────

async def income_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_amount"))
    return INC_AMOUNT


async def income_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        amount = float(update.message.text.strip())
    except ValueError:
        await update.message.reply_text(t(uid, "invalid_number"))
        return INC_AMOUNT
    context.user_data["ledger_amount"] = amount
    await update.message.reply_text(t(uid, "ask_category"), reply_markup=_income_category_keyboard(uid))
    return INC_CATEGORY


async def income_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    cat_key = update.callback_query.data
    context.user_data["ledger_category"] = _CATEGORY_MAP.get(cat_key, LedgerCategory.other)
    await update.callback_query.message.reply_text(t(uid, "ask_description"))
    return INC_DESC


async def income_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    description = None if text == "/skip" else text

    amount = context.user_data["ledger_amount"]
    db = get_db()
    try:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END
        entry = LedgerEntry(
            farm_id=farm.id,
            entry_type=LedgerType.income,
            category=context.user_data["ledger_category"],
            amount=amount,
            description=description,
            recorded_at=date.today(),
        )
        db.add(entry)
        db.commit()
    finally:
        db.close()

    context.user_data.clear()
    await update.message.reply_text(t(uid, "income_added", amount=amount))
    return ConversationHandler.END


income_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(income_start, pattern="^finance_income$")],
    states={
        INC_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, income_amount)],
        INC_CATEGORY: [CallbackQueryHandler(income_category, pattern="^cat_")],
        INC_DESC: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, income_desc),
            MessageHandler(filters.Regex(r"^/skip$"), income_desc),
        ],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)


# ── Expense ConversationHandler ────────────────────────────────────────

async def expense_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_amount"))
    return EXP_AMOUNT


async def expense_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        amount = float(update.message.text.strip())
    except ValueError:
        await update.message.reply_text(t(uid, "invalid_number"))
        return EXP_AMOUNT
    context.user_data["ledger_amount"] = amount
    await update.message.reply_text(t(uid, "ask_category"), reply_markup=_expense_category_keyboard(uid))
    return EXP_CATEGORY


async def expense_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    cat_key = update.callback_query.data
    context.user_data["ledger_category"] = _CATEGORY_MAP.get(cat_key, LedgerCategory.other)
    await update.callback_query.message.reply_text(t(uid, "ask_description"))
    return EXP_DESC


async def expense_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    description = None if text == "/skip" else text

    amount = context.user_data["ledger_amount"]
    db = get_db()
    try:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END
        entry = LedgerEntry(
            farm_id=farm.id,
            entry_type=LedgerType.expense,
            category=context.user_data["ledger_category"],
            amount=amount,
            description=description,
            recorded_at=date.today(),
        )
        db.add(entry)
        db.commit()
    finally:
        db.close()

    context.user_data.clear()
    await update.message.reply_text(t(uid, "expense_added", amount=amount))
    return ConversationHandler.END


expense_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(expense_start, pattern="^finance_expense$")],
    states={
        EXP_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, expense_amount)],
        EXP_CATEGORY: [CallbackQueryHandler(expense_category, pattern="^cat_")],
        EXP_DESC: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, expense_desc),
            MessageHandler(filters.Regex(r"^/skip$"), expense_desc),
        ],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)


# ── Financial Summary ──────────────────────────────────────────────────

async def financial_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()

    today = date.today()
    month_start = today.replace(day=1)

    db = get_db()
    try:
        farm = get_user_farm(db, uid)
        if not farm:
            target = update.callback_query.message if update.callback_query else update.message
            await target.reply_text(t(uid, "error"))
            return
        entries = (
            db.query(LedgerEntry)
            .filter(
                LedgerEntry.farm_id == farm.id,
                LedgerEntry.recorded_at >= month_start,
                LedgerEntry.recorded_at <= today,
            )
            .all()
        )
    finally:
        db.close()

    total_income = sum(e.amount for e in entries if e.entry_type == LedgerType.income)
    total_expenses = sum(e.amount for e in entries if e.entry_type == LedgerType.expense)
    net = total_income - total_expenses

    msg = t(uid, "financial_summary", period="This Month", income=round(total_income, 2),
            expenses=round(total_expenses, 2), net=round(net, 2))

    target = update.callback_query.message if update.callback_query else update.message
    await target.reply_text(msg)
