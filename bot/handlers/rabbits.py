from datetime import date, datetime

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

from database import get_db, Farm, Gender, Rabbit, RabbitStatus, User
from bot.i18n import t

# ConversationHandler states
TAG, GENDER, BREED, BIRTH_DATE, WEIGHT = range(5)

# States for view/delete flows
VIEW_TAG, DELETE_TAG, DELETE_CONFIRM = range(5, 8)

STATUS_EMOJI = {
    RabbitStatus.active: "🟢",
    RabbitStatus.growing: "🔵",
    RabbitStatus.sold: "🟡",
    RabbitStatus.deceased: "🔴",
    RabbitStatus.archived: "⚪",
}

PAGE_SIZE = 10


def get_user_farm(session, telegram_id: int) -> Farm:
    user = session.query(User).filter_by(telegram_id=telegram_id).first()
    if not user:
        user = User(telegram_id=telegram_id, full_name="")
        session.add(user)
        session.flush()
        farm = Farm(user_id=user.id, name="My Farm")
        session.add(farm)
        session.commit()
        session.refresh(farm)
        return farm
    farm = session.query(Farm).filter_by(user_id=user.id).first()
    if not farm:
        farm = Farm(user_id=user.id, name="My Farm")
        session.add(farm)
        session.commit()
        session.refresh(farm)
    return farm


def _rabbit_age(birth_date) -> str:
    if not birth_date:
        return "-"
    delta = date.today() - birth_date
    days = delta.days
    if days < 30:
        return f"{days}d"
    months = days // 30
    if months < 12:
        return f"{months}mo"
    return f"{months // 12}y {months % 12}mo"


# ── Menu ─────────────────────────────────────────────────────────────────────

async def rabbit_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [
            InlineKeyboardButton(t(uid, "btn_add_rabbit"), callback_data="rabbit:add"),
            InlineKeyboardButton(t(uid, "btn_list_rabbits"), callback_data="rabbit:list"),
        ],
        [
            InlineKeyboardButton(t(uid, "btn_view_rabbit"), callback_data="rabbit:view"),
            InlineKeyboardButton(t(uid, "btn_delete_rabbit"), callback_data="rabbit:delete"),
        ],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    markup = InlineKeyboardMarkup(keyboard)
    text = t(uid, "rabbit_menu")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


# ── List rabbits ──────────────────────────────────────────────────────────────

async def list_rabbits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()

    page = int(context.args[0]) if context.args else 0
    if update.callback_query and update.callback_query.data.startswith("rabbit:list:"):
        page = int(update.callback_query.data.split(":")[-1])

    with get_db() as session:
        farm = get_user_farm(session, uid)
        rabbits = (
            session.query(Rabbit)
            .filter_by(farm_id=farm.id)
            .order_by(Rabbit.tag_id)
            .all()
        )

    if not rabbits:
        text = t(uid, "rabbit_list_empty")
        if update.callback_query:
            await update.callback_query.edit_message_text(text)
        else:
            await update.message.reply_text(text)
        return

    total = len(rabbits)
    start = page * PAGE_SIZE
    end = min(start + PAGE_SIZE, total)
    page_rabbits = rabbits[start:end]

    lines = []
    for r in page_rabbits:
        emoji = STATUS_EMOJI.get(r.status, "")
        breed = r.breed or "-"
        weight = f"{r.weight_kg} kg" if r.weight_kg else "-"
        gender = r.gender.value if r.gender else "-"
        lines.append(f"{emoji} {r.tag_id} - {gender} - {breed} - {weight}")

    text = "\n".join(lines)

    nav_buttons = []
    if page > 0:
        nav_buttons.append(
            InlineKeyboardButton("<<", callback_data=f"rabbit:list:{page - 1}")
        )
    if end < total:
        nav_buttons.append(
            InlineKeyboardButton(">>", callback_data=f"rabbit:list:{page + 1}")
        )

    keyboard = []
    if nav_buttons:
        keyboard.append(nav_buttons)
    keyboard.append([InlineKeyboardButton(t(uid, "btn_back"), callback_data="rabbit:menu")])
    markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


# ── Add rabbit conversation ───────────────────────────────────────────────────

async def add_rabbit_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()
    context.user_data["new_rabbit"] = {}
    text = t(uid, "ask_tag")
    if update.callback_query:
        await update.callback_query.edit_message_text(text)
    else:
        await update.message.reply_text(text)
    return TAG


async def ask_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip()
    context.user_data["new_rabbit"]["tag_id"] = tag

    keyboard = [
        [
            InlineKeyboardButton(t(uid, "btn_male"), callback_data="gender:male"),
            InlineKeyboardButton(t(uid, "btn_female"), callback_data="gender:female"),
        ]
    ]
    await update.message.reply_text(
        t(uid, "ask_gender"), reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return GENDER


async def ask_gender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    gender_value = update.callback_query.data.split(":")[1]
    context.user_data["new_rabbit"]["gender"] = gender_value
    await update.callback_query.edit_message_text(t(uid, "ask_breed"))
    return BREED


async def ask_breed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    if not text.startswith("/skip"):
        context.user_data["new_rabbit"]["breed"] = text
    await update.message.reply_text(t(uid, "ask_birth_date"))
    return BIRTH_DATE


async def ask_birth_date(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    if not text.startswith("/skip"):
        try:
            datetime.strptime(text, "%Y-%m-%d")
            context.user_data["new_rabbit"]["birth_date"] = text
        except ValueError:
            await update.message.reply_text(t(uid, "invalid_date"))
            return BIRTH_DATE
    await update.message.reply_text(t(uid, "ask_weight"))
    return WEIGHT


async def ask_weight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    if not text.startswith("/skip"):
        try:
            context.user_data["new_rabbit"]["weight_kg"] = float(text)
        except ValueError:
            await update.message.reply_text(t(uid, "invalid_number"))
            return WEIGHT
    return await save_rabbit(update, context)


async def save_rabbit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    data = context.user_data.get("new_rabbit", {})

    try:
        with get_db() as session:
            farm = get_user_farm(session, uid)

            existing = (
                session.query(Rabbit)
                .filter_by(farm_id=farm.id, tag_id=data["tag_id"])
                .first()
            )
            if existing:
                await update.message.reply_text(t(uid, "rabbit_exists"))
                context.user_data.pop("new_rabbit", None)
                return ConversationHandler.END

            birth_date = None
            if "birth_date" in data:
                birth_date = datetime.strptime(data["birth_date"], "%Y-%m-%d").date()

            rabbit = Rabbit(
                farm_id=farm.id,
                tag_id=data["tag_id"],
                gender=Gender(data["gender"]),
                breed=data.get("breed"),
                birth_date=birth_date,
                weight_kg=data.get("weight_kg"),
                status=RabbitStatus.active,
            )
            session.add(rabbit)
            session.commit()

        await update.message.reply_text(t(uid, "rabbit_added", tag=data["tag_id"]))
    except Exception:
        await update.message.reply_text(t(uid, "error"))
    finally:
        context.user_data.pop("new_rabbit", None)

    return ConversationHandler.END


async def cancel_rabbit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    context.user_data.pop("new_rabbit", None)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(t(uid, "operation_cancelled"))
    else:
        await update.message.reply_text(t(uid, "operation_cancelled"))
    return ConversationHandler.END


add_rabbit_conv = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(add_rabbit_start, pattern="^rabbit:add$"),
        CommandHandler("add_rabbit", add_rabbit_start),
    ],
    states={
        TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_tag)],
        GENDER: [CallbackQueryHandler(ask_gender, pattern="^gender:")],
        BREED: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_breed),
                CommandHandler("skip", ask_breed)],
        BIRTH_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_birth_date),
                     CommandHandler("skip", ask_birth_date)],
        WEIGHT: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_weight),
                 CommandHandler("skip", ask_weight)],
    },
    fallbacks=[
        CommandHandler("cancel", cancel_rabbit),
        CallbackQueryHandler(cancel_rabbit, pattern="^cancel$"),
    ],
    per_message=False,
)


# ── View rabbit ───────────────────────────────────────────────────────────────

async def view_rabbit_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(t(uid, "ask_tag"))
    else:
        await update.message.reply_text(t(uid, "ask_tag"))
    return VIEW_TAG


async def view_rabbit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip()

    with get_db() as session:
        farm = get_user_farm(session, uid)
        rabbit = (
            session.query(Rabbit)
            .filter_by(farm_id=farm.id, tag_id=tag)
            .first()
        )
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return ConversationHandler.END

        cage_label = rabbit.cage.label if rabbit.cage else "-"
        text = t(
            uid,
            "rabbit_profile",
            tag=rabbit.tag_id,
            gender=rabbit.gender.value if rabbit.gender else "-",
            breed=rabbit.breed or "-",
            status=rabbit.status.value if rabbit.status else "-",
            weight=rabbit.weight_kg if rabbit.weight_kg else "-",
            cage=cage_label,
            birth_date=str(rabbit.birth_date) if rabbit.birth_date else "-",
            age=_rabbit_age(rabbit.birth_date),
        )

    await update.message.reply_text(text)
    return ConversationHandler.END


view_rabbit_conv = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(view_rabbit_start, pattern="^rabbit:view$"),
        CommandHandler("view_rabbit", view_rabbit_start),
    ],
    states={
        VIEW_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, view_rabbit)],
    },
    fallbacks=[CommandHandler("cancel", cancel_rabbit)],
    per_message=False,
)


# ── Delete rabbit ─────────────────────────────────────────────────────────────

async def delete_rabbit_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(t(uid, "ask_tag"))
    else:
        await update.message.reply_text(t(uid, "ask_tag"))
    return DELETE_TAG


async def delete_rabbit_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip()
    context.user_data["delete_tag"] = tag

    keyboard = [
        [
            InlineKeyboardButton(t(uid, "btn_yes"), callback_data="delete:yes"),
            InlineKeyboardButton(t(uid, "btn_no"), callback_data="delete:no"),
        ]
    ]
    await update.message.reply_text(
        f"Delete rabbit {tag}?", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return DELETE_CONFIRM


async def delete_rabbit_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    choice = update.callback_query.data.split(":")[1]

    if choice == "no":
        await update.callback_query.edit_message_text(t(uid, "operation_cancelled"))
        context.user_data.pop("delete_tag", None)
        return ConversationHandler.END

    tag = context.user_data.get("delete_tag")
    try:
        with get_db() as session:
            farm = get_user_farm(session, uid)
            rabbit = (
                session.query(Rabbit)
                .filter_by(farm_id=farm.id, tag_id=tag)
                .first()
            )
            if not rabbit:
                await update.callback_query.edit_message_text(t(uid, "rabbit_not_found"))
            else:
                session.delete(rabbit)
                session.commit()
                await update.callback_query.edit_message_text(t(uid, "rabbit_deleted", tag=tag))
    except Exception:
        await update.callback_query.edit_message_text(t(uid, "error"))
    finally:
        context.user_data.pop("delete_tag", None)

    return ConversationHandler.END


delete_rabbit_conv = ConversationHandler(
    entry_points=[
        CallbackQueryHandler(delete_rabbit_start, pattern="^rabbit:delete$"),
        CommandHandler("delete_rabbit", delete_rabbit_start),
    ],
    states={
        DELETE_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, delete_rabbit_confirm)],
        DELETE_CONFIRM: [CallbackQueryHandler(delete_rabbit_execute, pattern="^delete:")],
    },
    fallbacks=[CommandHandler("cancel", cancel_rabbit)],
    per_message=False,
)
