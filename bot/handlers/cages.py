from sqlalchemy.exc import IntegrityError
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from database import get_db, Cage, CageZone
from bot.i18n import t
from bot.handlers.rabbits import get_user_farm

# ConversationHandler states
LABEL, ZONE = range(2)


# ── Menu ──────────────────────────────────────────────────────────────────────

async def cage_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [
            InlineKeyboardButton(t(uid, "btn_add_cage"), callback_data="cage:add"),
            InlineKeyboardButton(t(uid, "btn_list_cages"), callback_data="cage:list"),
        ],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    text = t(uid, "cage_menu")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


# ── List cages ────────────────────────────────────────────────────────────────

async def list_cages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()

    with get_db() as session:
        farm = get_user_farm(session, uid)
        cages = (
            session.query(Cage)
            .filter_by(farm_id=farm.id)
            .order_by(Cage.label)
            .all()
        )

        if not cages:
            text = t(uid, "cage_list_empty")
            if update.callback_query:
                await update.callback_query.edit_message_text(text)
            else:
                await update.message.reply_text(text)
            return

        lines = []
        for cage in cages:
            occupancy = len(cage.rabbits)
            zone = cage.zone.value if cage.zone else "-"
            lines.append(f"{cage.label} [{zone}] - {occupancy} rabbits")

    text = "\n".join(lines)
    keyboard = [[InlineKeyboardButton(t(uid, "btn_back"), callback_data="cage:menu")]]
    markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


# ── Add cage conversation ─────────────────────────────────────────────────────

async def add_cage_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()
    context.user_data["new_cage"] = {}
    text = t(uid, "ask_cage_label")
    if update.callback_query:
        await update.callback_query.edit_message_text(text)
    else:
        await update.message.reply_text(text)
    return LABEL


async def ask_cage_label(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    label = update.message.text.strip()
    context.user_data["new_cage"]["label"] = label

    keyboard = [
        [
            InlineKeyboardButton(t(uid, "btn_production"), callback_data="zone:production"),
            InlineKeyboardButton(t(uid, "btn_fattening"), callback_data="zone:fattening"),
            InlineKeyboardButton(t(uid, "btn_quarantine"), callback_data="zone:quarantine"),
        ]
    ]
    await update.message.reply_text(
        t(uid, "ask_cage_zone"), reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ZONE


async def ask_cage_zone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    zone_value = update.callback_query.data.split(":")[1]
    context.user_data["new_cage"]["zone"] = zone_value

    data = context.user_data.get("new_cage", {})
    try:
        with get_db() as session:
            farm = get_user_farm(session, uid)

            existing = (
                session.query(Cage)
                .filter_by(farm_id=farm.id, label=data["label"])
                .first()
            )
            if existing:
                await update.callback_query.edit_message_text(t(uid, "cage_exists"))
                context.user_data.pop("new_cage", None)
                return ConversationHandler.END

            cage = Cage(
                farm_id=farm.id,
                label=data["label"],
                zone=CageZone(data["zone"]),
            )
            session.add(cage)
            session.commit()

        await update.callback_query.edit_message_text(
            t(uid, "cage_added", label=data["label"])
        )
    except Exception:
        await update.callback_query.edit_message_text(t(uid, "error"))
    finally:
        context.user_data.pop("new_cage", None)

    return ConversationHandler.END


async def cancel_cage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data.pop("new_cage", None)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(t(uid, "operation_cancelled"))
    else:
        await update.message.reply_text(t(uid, "operation_cancelled"))
    return ConversationHandler.END


add_cage_conv = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(add_cage_start, pattern="^cage:add$"),
        CommandHandler("add_cage", add_cage_start),
    ],
    states={
        LABEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_cage_label)],
        ZONE: [CallbackQueryHandler(ask_cage_zone, pattern="^zone:")],
    },
    fallbacks=[
        CommandHandler("cancel", cancel_cage),
        CallbackQueryHandler(cancel_cage, pattern="^cancel$"),
    ],
    per_message=False,
)
