from datetime import date, timedelta

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from config import (
    GESTATION_DAYS,
    PREGNANCY_CHECK_DAY,
    REMATE_AFTER_WEANING_DAYS,
    WEANING_DAYS,
)
from database import (
    BreedingSession,
    BreedingStatus,
    Farm,
    Gender,
    Litter,
    LitterStatus,
    Rabbit,
    RabbitStatus,
    User,
    get_db,
)
from bot.i18n import t
from bot.handlers.rabbits import get_user_farm

# ── ConversationHandler states ──────────────────────────────────────────────

MOTHER_TAG, FATHER_TAG, MATING_DATE = range(3)
BIRTH_MOTHER, BORN_ALIVE, BORN_DEAD = range(3, 6)
WEAN_MOTHER, WEANED_COUNT = range(6, 8)
CHECK_MOTHER, CHECK_RESULT = range(8, 10)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _uid(update: Update) -> int:
    if update.callback_query:
        return update.callback_query.from_user.id
    return update.effective_user.id


async def _reply(update: Update, text: str, reply_markup=None):
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup)
    else:
        await update.message.reply_text(text, reply_markup=reply_markup)


def _find_rabbit(db, farm_id: int, tag: str):
    return (
        db.query(Rabbit)
        .filter(Rabbit.farm_id == farm_id, Rabbit.tag_id == tag)
        .first()
    )


def _active_session_for_mother(db, farm_id: int, mother_id: int):
    return (
        db.query(BreedingSession)
        .filter(
            BreedingSession.farm_id == farm_id,
            BreedingSession.mother_id == mother_id,
            BreedingSession.status.in_(
                [BreedingStatus.mated, BreedingStatus.confirmed_pregnant]
            ),
        )
        .order_by(BreedingSession.mating_date.desc())
        .first()
    )


def _nursing_litter_for_mother(db, farm_id: int, mother_id: int):
    return (
        db.query(Litter)
        .join(BreedingSession, Litter.breeding_session_id == BreedingSession.id)
        .filter(
            BreedingSession.farm_id == farm_id,
            BreedingSession.mother_id == mother_id,
            Litter.status == LitterStatus.nursing,
        )
        .order_by(Litter.created_at.desc())
        .first()
    )


# ── Breeding menu ────────────────────────────────────────────────────────────

async def breeding_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = _uid(update)
    keyboard = [
        [InlineKeyboardButton(t(uid, "btn_new_mating"), callback_data="breeding:new_mating")],
        [InlineKeyboardButton(t(uid, "btn_record_birth"), callback_data="breeding:record_birth")],
        [InlineKeyboardButton(t(uid, "btn_record_weaning"), callback_data="breeding:record_weaning")],
        [InlineKeyboardButton(t(uid, "btn_pregnancy_check"), callback_data="breeding:pregnancy_check")],
        [InlineKeyboardButton(t(uid, "btn_active_pregnancies"), callback_data="breeding:active_pregnancies")],
        [InlineKeyboardButton(t(uid, "btn_breeding_history"), callback_data="breeding:history")],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    if update.callback_query:
        await update.callback_query.answer()
    await _reply(update, t(uid, "breeding_menu"), InlineKeyboardMarkup(keyboard))


# ── New Mating conversation ──────────────────────────────────────────────────

async def mating_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    uid = update.callback_query.from_user.id
    context.user_data.clear()
    await update.callback_query.edit_message_text(t(uid, "ask_mother_tag"))
    return MOTHER_TAG


async def mating_mother_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip().upper()

    with get_db() as db:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END

        rabbit = _find_rabbit(db, farm.id, tag)
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return MOTHER_TAG

        if rabbit.gender != Gender.female:
            await update.message.reply_text(t(uid, "invalid_input"))
            return MOTHER_TAG

        context.user_data["mating_mother_id"] = rabbit.id
        context.user_data["mating_mother_tag"] = rabbit.tag_id
        context.user_data["farm_id"] = farm.id

    await update.message.reply_text(t(uid, "ask_father_tag"))
    return FATHER_TAG


async def mating_father_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()

    if text.lower() == "/skip":
        context.user_data["mating_father_id"] = None
    else:
        tag = text.upper()
        farm_id = context.user_data["farm_id"]

        with get_db() as db:
            rabbit = _find_rabbit(db, farm_id, tag)
            if not rabbit:
                await update.message.reply_text(t(uid, "rabbit_not_found"))
                return FATHER_TAG

            if rabbit.gender != Gender.male:
                await update.message.reply_text(t(uid, "invalid_input"))
                return FATHER_TAG

            context.user_data["mating_father_id"] = rabbit.id

    await update.message.reply_text(t(uid, "ask_mating_date"))
    return MATING_DATE


async def mating_date_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip().lower()

    if text == "today":
        mating_date = date.today()
    else:
        try:
            mating_date = date.fromisoformat(text)
        except ValueError:
            await update.message.reply_text(t(uid, "invalid_date"))
            return MATING_DATE

    expected_delivery = mating_date + timedelta(days=GESTATION_DAYS)
    check_date = mating_date + timedelta(days=PREGNANCY_CHECK_DAY)
    farm_id = context.user_data["farm_id"]
    mother_id = context.user_data["mating_mother_id"]
    father_id = context.user_data.get("mating_father_id")
    mother_tag = context.user_data["mating_mother_tag"]

    with get_db() as db:
        session = BreedingSession(
            farm_id=farm_id,
            mother_id=mother_id,
            father_id=father_id,
            mating_date=mating_date,
            expected_delivery=expected_delivery,
            status=BreedingStatus.mated,
        )
        db.add(session)
        db.commit()

    await update.message.reply_text(
        t(
            uid,
            "mating_recorded",
            mother=mother_tag,
            expected=expected_delivery.isoformat(),
            check_date=check_date.isoformat(),
        )
    )
    return ConversationHandler.END


async def mating_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = _uid(update)
    if update.callback_query:
        await update.callback_query.answer()
    await _reply(update, t(uid, "operation_cancelled"))
    return ConversationHandler.END


mating_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(mating_start, pattern="^breeding:new_mating$")],
    states={
        MOTHER_TAG: [MessageHandler(filters.TEXT & ~filters.COMMAND, mating_mother_tag)],
        FATHER_TAG: [MessageHandler(filters.TEXT, mating_father_tag)],
        MATING_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, mating_date_received)],
    },
    fallbacks=[CallbackQueryHandler(mating_cancel, pattern="^cancel$")],
)


# ── Record Birth conversation ─────────────────────────────────────────────────

async def birth_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    uid = update.callback_query.from_user.id
    context.user_data.clear()
    await update.callback_query.edit_message_text(t(uid, "ask_mother_tag"))
    return BIRTH_MOTHER


async def birth_mother_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip().upper()

    with get_db() as db:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END

        rabbit = _find_rabbit(db, farm.id, tag)
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return BIRTH_MOTHER

        session = _active_session_for_mother(db, farm.id, rabbit.id)
        if not session:
            await update.message.reply_text(t(uid, "no_active_pregnancy"))
            return ConversationHandler.END

        context.user_data["birth_session_id"] = session.id
        context.user_data["birth_farm_id"] = farm.id
        context.user_data["birth_mother_tag"] = rabbit.tag_id

    await update.message.reply_text(t(uid, "ask_born_alive"))
    return BORN_ALIVE


async def birth_born_alive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        count = int(update.message.text.strip())
        if count < 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(t(uid, "invalid_number"))
        return BORN_ALIVE

    context.user_data["born_alive"] = count
    await update.message.reply_text(t(uid, "ask_born_dead"))
    return BORN_DEAD


async def birth_born_dead(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        count = int(update.message.text.strip())
        if count < 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(t(uid, "invalid_number"))
        return BORN_DEAD

    today = date.today()
    expected_weaning = today + timedelta(days=WEANING_DAYS)
    session_id = context.user_data["birth_session_id"]
    farm_id = context.user_data["birth_farm_id"]
    born_alive = context.user_data["born_alive"]
    born_dead = count
    mother_tag = context.user_data["birth_mother_tag"]

    with get_db() as db:
        session = db.query(BreedingSession).filter(BreedingSession.id == session_id).first()
        session.status = BreedingStatus.delivered
        session.actual_delivery = today

        litter = Litter(
            farm_id=farm_id,
            breeding_session_id=session_id,
            born_alive=born_alive,
            born_dead=born_dead,
            expected_weaning=expected_weaning,
            status=LitterStatus.nursing,
        )
        db.add(litter)
        db.commit()

    await update.message.reply_text(
        t(
            uid,
            "birth_recorded",
            mother=mother_tag,
            alive=born_alive,
            dead=born_dead,
            weaning=expected_weaning.isoformat(),
        )
    )
    return ConversationHandler.END


birth_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(birth_start, pattern="^breeding:record_birth$")],
    states={
        BIRTH_MOTHER: [MessageHandler(filters.TEXT & ~filters.COMMAND, birth_mother_tag)],
        BORN_ALIVE: [MessageHandler(filters.TEXT & ~filters.COMMAND, birth_born_alive)],
        BORN_DEAD: [MessageHandler(filters.TEXT & ~filters.COMMAND, birth_born_dead)],
    },
    fallbacks=[CallbackQueryHandler(mating_cancel, pattern="^cancel$")],
)


# ── Record Weaning conversation ───────────────────────────────────────────────

async def weaning_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    uid = update.callback_query.from_user.id
    context.user_data.clear()
    await update.callback_query.edit_message_text(t(uid, "ask_mother_tag"))
    return WEAN_MOTHER


async def weaning_mother_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip().upper()

    with get_db() as db:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END

        rabbit = _find_rabbit(db, farm.id, tag)
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return WEAN_MOTHER

        litter = _nursing_litter_for_mother(db, farm.id, rabbit.id)
        if not litter:
            await update.message.reply_text(t(uid, "no_nursing_litter"))
            return ConversationHandler.END

        context.user_data["wean_litter_id"] = litter.id
        context.user_data["wean_farm_id"] = farm.id
        context.user_data["wean_mother_tag"] = rabbit.tag_id

    await update.message.reply_text(t(uid, "ask_weaned_count"))
    return WEANED_COUNT


async def weaning_count_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        count = int(update.message.text.strip())
        if count < 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(t(uid, "invalid_number"))
        return WEANED_COUNT

    today = date.today()
    remate_date = today + timedelta(days=REMATE_AFTER_WEANING_DAYS)
    litter_id = context.user_data["wean_litter_id"]
    farm_id = context.user_data["wean_farm_id"]
    mother_tag = context.user_data["wean_mother_tag"]

    with get_db() as db:
        litter = db.query(Litter).filter(Litter.id == litter_id).first()
        litter.status = LitterStatus.weaned
        litter.weaned_count = count
        litter.weaning_date = today

        genders = [Gender.male, Gender.female]
        for i in range(1, count + 1):
            offspring_tag = f"{mother_tag}-K{i}"
            offspring_gender = genders[i % 2]
            offspring = Rabbit(
                farm_id=farm_id,
                parent_litter_id=litter_id,
                tag_id=offspring_tag,
                gender=offspring_gender,
                status=RabbitStatus.growing,
                birth_date=litter.breeding_session.actual_delivery if litter.breeding_session else None,
            )
            db.add(offspring)

        db.commit()

    await update.message.reply_text(
        t(
            uid,
            "weaning_recorded",
            mother=mother_tag,
            count=count,
            remate_date=remate_date.isoformat(),
        )
    )
    return ConversationHandler.END


weaning_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(weaning_start, pattern="^breeding:record_weaning$")],
    states={
        WEAN_MOTHER: [MessageHandler(filters.TEXT & ~filters.COMMAND, weaning_mother_tag)],
        WEANED_COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, weaning_count_received)],
    },
    fallbacks=[CallbackQueryHandler(mating_cancel, pattern="^cancel$")],
)


# ── Pregnancy Check conversation ──────────────────────────────────────────────

async def pregnancy_check_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    uid = update.callback_query.from_user.id
    context.user_data.clear()
    await update.callback_query.edit_message_text(t(uid, "ask_mother_tag"))
    return CHECK_MOTHER


async def pregnancy_check_mother_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    tag = update.message.text.strip().upper()

    with get_db() as db:
        farm = get_user_farm(db, uid)
        if not farm:
            await update.message.reply_text(t(uid, "error"))
            return ConversationHandler.END

        rabbit = _find_rabbit(db, farm.id, tag)
        if not rabbit:
            await update.message.reply_text(t(uid, "rabbit_not_found"))
            return CHECK_MOTHER

        session = (
            db.query(BreedingSession)
            .filter(
                BreedingSession.farm_id == farm.id,
                BreedingSession.mother_id == rabbit.id,
                BreedingSession.status == BreedingStatus.mated,
            )
            .order_by(BreedingSession.mating_date.desc())
            .first()
        )

        if not session:
            await update.message.reply_text(t(uid, "no_active_pregnancy"))
            return ConversationHandler.END

        context.user_data["check_session_id"] = session.id
        context.user_data["check_mother_tag"] = rabbit.tag_id

    keyboard = [
        [
            InlineKeyboardButton(t(uid, "btn_yes"), callback_data="preg_check:yes"),
            InlineKeyboardButton(t(uid, "btn_no"), callback_data="preg_check:no"),
        ]
    ]
    await update.message.reply_text(
        t(uid, "btn_pregnancy_check"),
        reply_markup=InlineKeyboardMarkup(keyboard),
    )
    return CHECK_RESULT


async def pregnancy_check_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()
    uid = update.callback_query.from_user.id
    result = update.callback_query.data.split(":")[1]
    session_id = context.user_data["check_session_id"]
    mother_tag = context.user_data["check_mother_tag"]

    with get_db() as db:
        session = db.query(BreedingSession).filter(BreedingSession.id == session_id).first()
        if result == "yes":
            session.status = BreedingStatus.confirmed_pregnant
            db.commit()
            await update.callback_query.edit_message_text(
                t(uid, "pregnancy_confirmed", mother=mother_tag)
            )
        else:
            session.status = BreedingStatus.confirmed_not_pregnant
            db.commit()
            await update.callback_query.edit_message_text(
                t(uid, "pregnancy_negative", mother=mother_tag)
            )

    return ConversationHandler.END


pregnancy_check_conv = ConversationHandler(
    entry_points=[CallbackQueryHandler(pregnancy_check_start, pattern="^breeding:pregnancy_check$")],
    states={
        CHECK_MOTHER: [MessageHandler(filters.TEXT & ~filters.COMMAND, pregnancy_check_mother_tag)],
        CHECK_RESULT: [CallbackQueryHandler(pregnancy_check_result, pattern="^preg_check:")],
    },
    fallbacks=[CallbackQueryHandler(mating_cancel, pattern="^cancel$")],
)


# ── Active Pregnancies ────────────────────────────────────────────────────────

async def active_pregnancies(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
    uid = _uid(update)
    today = date.today()

    with get_db() as db:
        farm = get_user_farm(db, uid)
        if not farm:
            await _reply(update, t(uid, "error"))
            return

        sessions = (
            db.query(BreedingSession)
            .filter(
                BreedingSession.farm_id == farm.id,
                BreedingSession.status.in_(
                    [BreedingStatus.mated, BreedingStatus.confirmed_pregnant]
                ),
            )
            .all()
        )

        if not sessions:
            await _reply(update, t(uid, "no_active_pregnancies"))
            return

        lines = [t(uid, "active_pregnancies_header")]
        for s in sessions:
            days_remaining = (s.expected_delivery - today).days
            lines.append(
                t(
                    uid,
                    "pregnancy_row",
                    mother=s.mother.tag_id,
                    due=s.expected_delivery.isoformat(),
                    days=days_remaining,
                )
            )

    await _reply(update, "\n".join(lines))


# ── Breeding History ──────────────────────────────────────────────────────────

async def breeding_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
    uid = _uid(update)

    with get_db() as db:
        farm = get_user_farm(db, uid)
        if not farm:
            await _reply(update, t(uid, "error"))
            return

        sessions = (
            db.query(BreedingSession)
            .filter(BreedingSession.farm_id == farm.id)
            .order_by(BreedingSession.mating_date.desc())
            .limit(20)
            .all()
        )

        if not sessions:
            await _reply(update, t(uid, "no_active_pregnancies"))
            return

        lines = []
        for s in sessions:
            born_alive = s.litter.born_alive if s.litter else "-"
            lines.append(
                f"{s.mother.tag_id} | {s.mating_date.isoformat()} | {s.status.value} | {born_alive}"
            )

    await _reply(update, "\n".join(lines))
