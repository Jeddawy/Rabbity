from datetime import date, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from database import get_db, Rabbit, HealthRecord, HealthRecordType
from bot.i18n import t
from bot.handlers.rabbits import get_user_farm

# State constants — offset 100
HEALTH_TAG, VACCINE_NAME, NEXT_DOSE = 100, 101, 102
TREAT_TAG, TREAT_DESC, TREAT_MED = 103, 104, 105
HIST_TAG = 106


# ── Menu ───────────────────────────────────────────────────────────────

async def health_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [InlineKeyboardButton(t(uid, "btn_add_vaccination"), callback_data="health_vaccination")],
        [InlineKeyboardButton(t(uid, "btn_add_treatment"), callback_data="health_treatment")],
        [InlineKeyboardButton(t(uid, "btn_health_history"), callback_data="health_history")],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    msg = t(uid, "health_menu")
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


# ── Vaccination ConversationHandler ────────────────────────────────────

async def vacc_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_health_rabbit_tag"))
    return HEALTH_TAG


async def vacc_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
        return HEALTH_TAG
    context.user_data["health_rabbit_id"] = rabbit.id
    context.user_data["health_rabbit_tag"] = rabbit.tag_id
    await update.message.reply_text(t(uid, "ask_vaccine_name"))
    return VACCINE_NAME


async def vacc_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data["vaccine_name"] = update.message.text.strip()
    await update.message.reply_text(t(uid, "ask_next_dose_date"))
    return NEXT_DOSE


async def vacc_dose(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    next_due = None
    if text != "/skip":
        try:
            next_due = date.fromisoformat(text)
        except ValueError:
            await update.message.reply_text(t(uid, "invalid_date"))
            return NEXT_DOSE

    db = get_db()
    try:
        record = HealthRecord(
            rabbit_id=context.user_data["health_rabbit_id"],
            record_type=HealthRecordType.vaccination,
            description=context.user_data["vaccine_name"],
            next_due_date=next_due,
            recorded_at=date.today(),
        )
        db.add(record)
        db.commit()
    finally:
        db.close()

    tag = context.user_data["health_rabbit_tag"]
    context.user_data.clear()
    await update.message.reply_text(t(uid, "vaccination_added", tag=tag))
    return ConversationHandler.END


vaccination_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(vacc_start, pattern="^health_vaccination$")],
    states={
        HEALTH_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, vacc_tag)],
        VACCINE_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, vacc_name)],
        NEXT_DOSE: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, vacc_dose),
            MessageHandler(filters.Regex(r"^/skip$"), vacc_dose),
        ],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)


# ── Treatment ConversationHandler ──────────────────────────────────────

async def treat_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_health_rabbit_tag"))
    return TREAT_TAG


async def treat_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
        return TREAT_TAG
    context.user_data["health_rabbit_id"] = rabbit.id
    context.user_data["health_rabbit_tag"] = rabbit.tag_id
    await update.message.reply_text(t(uid, "ask_treatment_desc"))
    return TREAT_DESC


async def treat_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data["treat_desc"] = update.message.text.strip()
    await update.message.reply_text(t(uid, "ask_medication"))
    return TREAT_MED


async def treat_med(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    medication = None if text == "/skip" else text

    db = get_db()
    try:
        record = HealthRecord(
            rabbit_id=context.user_data["health_rabbit_id"],
            record_type=HealthRecordType.treatment,
            description=context.user_data["treat_desc"],
            medication=medication,
            recorded_at=date.today(),
        )
        db.add(record)
        db.commit()
    finally:
        db.close()

    tag = context.user_data["health_rabbit_tag"]
    context.user_data.clear()
    await update.message.reply_text(t(uid, "treatment_added", tag=tag))
    return ConversationHandler.END


treatment_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(treat_start, pattern="^health_treatment$")],
    states={
        TREAT_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, treat_tag)],
        TREAT_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, treat_desc)],
        TREAT_MED: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, treat_med),
            MessageHandler(filters.Regex(r"^/skip$"), treat_med),
        ],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)


# ── Health History ConversationHandler ─────────────────────────────────

async def history_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_health_rabbit_tag"))
    return HIST_TAG


async def history_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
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
            return HIST_TAG
        records = (
            db.query(HealthRecord)
            .filter(HealthRecord.rabbit_id == rabbit.id)
            .order_by(HealthRecord.recorded_at.desc())
            .limit(20)
            .all()
        )
    finally:
        db.close()

    if not records:
        await update.message.reply_text(t(uid, "health_history_empty"))
        return ConversationHandler.END

    lines = [f"Health history for {rabbit.tag_id}:\n"]
    for r in records:
        line = f"{r.recorded_at} [{r.record_type.value}] {r.description}"
        if r.medication:
            line += f" | Med: {r.medication}"
        if r.next_due_date:
            line += f" | Next: {r.next_due_date}"
        lines.append(line)

    await update.message.reply_text("\n".join(lines))
    return ConversationHandler.END


health_history_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(history_start, pattern="^health_history$")],
    states={
        HIST_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, history_tag)],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)
