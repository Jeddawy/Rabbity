from datetime import date, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

from database import get_db, Rabbit, BreedingSession, Litter
from bot.i18n import t
from bot.handlers.rabbits import get_user_farm

# State constants — offset 400
PED_TAG = 400
OFF_TAG = 401


# ── Menu ───────────────────────────────────────────────────────────────

async def pedigree_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [InlineKeyboardButton(t(uid, "btn_view_pedigree"), callback_data="pedigree_view")],
        [InlineKeyboardButton(t(uid, "btn_view_offspring"), callback_data="pedigree_offspring")],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    msg = t(uid, "pedigree_menu")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(keyboard))


# ── Helpers ────────────────────────────────────────────────────────────

def _find_rabbit(farm_id: int, tag: str, db):
    return db.query(Rabbit).filter(
        Rabbit.farm_id == farm_id,
        Rabbit.tag_id == tag.upper(),
    ).first()


def _rabbit_label(rabbit) -> str:
    if not rabbit:
        return "Unknown"
    gender = rabbit.gender.value if rabbit.gender else "?"
    breed = rabbit.breed or "?"
    return f"{rabbit.tag_id} ({gender}, {breed})"


def _build_pedigree(rabbit, db, depth: int = 0, max_depth: int = 3) -> str:
    if not rabbit or depth >= max_depth:
        return ""

    indent = "  " * depth
    lines = []

    if depth == 0:
        lines.append(_rabbit_label(rabbit))

    mother = None
    father = None

    if rabbit.parent_litter_id:
        litter = db.query(Litter).filter(Litter.id == rabbit.parent_litter_id).first()
        if litter and litter.breeding_session_id:
            session = db.query(BreedingSession).filter(
                BreedingSession.id == litter.breeding_session_id
            ).first()
            if session:
                mother = db.query(Rabbit).filter(Rabbit.id == session.mother_id).first()
                if session.father_id:
                    father = db.query(Rabbit).filter(Rabbit.id == session.father_id).first()

    if mother:
        lines.append(f"{indent}  Mother: {_rabbit_label(mother)}")
        subtree = _build_pedigree(mother, db, depth + 1, max_depth)
        if subtree:
            for sub_line in subtree.splitlines():
                lines.append(f"  {sub_line}")
    else:
        lines.append(f"{indent}  Mother: Unknown")

    if father:
        lines.append(f"{indent}  Father: {_rabbit_label(father)}")
        subtree = _build_pedigree(father, db, depth + 1, max_depth)
        if subtree:
            for sub_line in subtree.splitlines():
                lines.append(f"  {sub_line}")
    else:
        lines.append(f"{indent}  Father: Unknown")

    return "\n".join(lines)


async def _cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data.clear()
    await update.message.reply_text(t(uid, "operation_cancelled"))
    return ConversationHandler.END


# ── View Pedigree ConversationHandler ──────────────────────────────────

async def pedigree_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_pedigree_tag"))
    return PED_TAG


async def pedigree_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip()
    db = get_db()
    try:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END
        rabbit = _find_rabbit(farm.id, tag, db)
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return PED_TAG

        tree = _build_pedigree(rabbit, db, depth=0, max_depth=3)
    finally:
        db.close()

    if not tree:
        await update.message.reply_text(t(uid, "no_pedigree"))
        return ConversationHandler.END

    header = t(uid, "pedigree_header", tag=rabbit.tag_id)
    await update.message.reply_text(f"{header}\n\n{tree}")
    return ConversationHandler.END


view_pedigree_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(pedigree_start, pattern="^pedigree_view$")],
    states={
        PED_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, pedigree_tag)],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)


# ── View Offspring ConversationHandler ─────────────────────────────────

async def offspring_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    await update.callback_query.message.reply_text(t(uid, "ask_pedigree_tag"))
    return OFF_TAG


async def offspring_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip()
    db = get_db()
    try:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END
        rabbit = _find_rabbit(farm.id, tag, db)
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return OFF_TAG

        sessions = (
            db.query(BreedingSession)
            .filter(
                (BreedingSession.mother_id == rabbit.id) |
                (BreedingSession.father_id == rabbit.id)
            )
            .all()
        )

        lines = []
        for session in sessions:
            if not session.litter:
                continue
            litter = session.litter
            offspring = (
                db.query(Rabbit)
                .filter(Rabbit.parent_litter_id == litter.id)
                .all()
            )
            if not offspring:
                continue
            litter_date = session.actual_delivery or session.expected_delivery
            tags = ", ".join(r.tag_id for r in offspring)
            lines.append(f"Litter ({litter_date}): {tags}")
    finally:
        db.close()

    header = t(uid, "offspring_header", tag=rabbit.tag_id)
    if not lines:
        await update.message.reply_text(f"{header}\n{t(uid, 'no_offspring')}")
    else:
        await update.message.reply_text(f"{header}\n" + "\n".join(lines))

    return ConversationHandler.END


view_offspring_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(offspring_start, pattern="^pedigree_offspring$")],
    states={
        OFF_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, offspring_tag)],
    },
    fallbacks=[MessageHandler(filters.Regex(r"^/cancel$"), _cancel)],
    allow_reentry=True,
)
