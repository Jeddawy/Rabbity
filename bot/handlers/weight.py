from datetime import date, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from database import get_db, Rabbit, WeightLog
from bot.i18n import t
from bot.handlers.rabbits import get_user_farm

# State constants — offset 300
WT_TAG, WT_VALUE = 300, 301
WH_TAG = 302


# ── Menu ───────────────────────────────────────────────────────────────

async def weight_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [InlineKeyboardButton(t(uid, "btn_log_weight"), callback_data="weight_log")],
        [InlineKeyboardButton(t(uid, "btn_weight_history"), callback_data="weight_history")],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    msg = t(uid, "weight_menu")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


# ── Helpers ────────────────────────────────────────────────────────────

def _find_rabbit(farm_id: int, tag: str):
    db = get_db()
    try:
        return db.query(Rabbit).filter(
            Rabbit.farm_id == farm_id,
            Rabbit.tag_id == tag.upper(),
        ).first()
    finally:
        db.close()


async def _cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data.clear()
    await update.message.reply_text(t(uid, "operation_cancelled"))
    return ConversationHandler.END


# ── Log Weight ConversationHandler ─────────────────────────────────────

async def log_weight_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_tag"))
    return WT_TAG


async def log_weight_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip()
    db = get_db()
    try:
        farm = get_user_farm(db, uid)
    finally:
        db.close()
    if not farm:
        await update.message.reply_text(t(uid, "error"))
        return ConversationHandler.END
    rabbit = _find_rabbit(farm.id, tag)
    if not rabbit:
        await update.message.reply_text(t(uid, "rabbit_not_found"))
        return WT_TAG
    context.user_data["wt_rabbit_id"] = rabbit.id
    context.user_data["wt_rabbit_tag"] = rabbit.tag_id
    context.user_data["wt_farm_id"] = farm.id
    await update.message.reply_text(t(uid, "ask_weight_value"))
    return WT_VALUE


async def log_weight_value(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        weight = float(update.message.text.strip())
    except ValueError:
        await update.message.reply_text(t(uid, "invalid_number"))
        return WT_VALUE

    rabbit_id = context.user_data["wt_rabbit_id"]
    farm_id = context.user_data["wt_farm_id"]
    tag = context.user_data["wt_rabbit_tag"]

    db = get_db()
    try:
        log = WeightLog(
            farm_id=farm_id,
            rabbit_id=rabbit_id,
            weight_kg=weight,
            recorded_date=date.today(),
        )
        db.add(log)
        rabbit = db.query(Rabbit).filter(Rabbit.id == rabbit_id).first()
        if rabbit:
            rabbit.weight_kg = weight
        db.commit()
    finally:
        db.close()

    context.user_data.clear()
    await update.message.reply_text(t(uid, "weight_logged", weight=weight, tag=tag))
    return ConversationHandler.END


log_weight_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(log_weight_start, pattern="^weight_log$")],
    states={
        WT_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, log_weight_tag)],
        WT_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, log_weight_value)],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)


# ── Weight History ConversationHandler ─────────────────────────────────

async def weight_history_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_tag"))
    return WH_TAG


async def weight_history_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip()
    db = get_db()
    try:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END
        rabbit = _find_rabbit(farm.id, tag)
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return WH_TAG
        logs = (
            db.query(WeightLog)
            .filter(WeightLog.rabbit_id == rabbit.id)
            .order_by(WeightLog.recorded_date.asc())
            .all()
        )
    finally:
        db.close()

    if not logs:
        await update.message.reply_text(t(uid, "weight_history_empty"))
        return ConversationHandler.END

    lines = [f"Weight history for {rabbit.tag_id}:\n"]
    for log in logs:
        lines.append(f"{log.recorded_date}: {log.weight_kg} kg")

    await update.message.reply_text("\n".join(lines))
    return ConversationHandler.END


weight_history_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(weight_history_start, pattern="^weight_history$")],
    states={
        WH_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, weight_history_tag)],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)
