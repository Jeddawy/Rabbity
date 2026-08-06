from datetime import date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from sqlalchemy import func

from database import (
    get_db, Rabbit, Cage, BreedingSession, Litter, LedgerEntry,
    RabbitStatus, BreedingStatus, LitterStatus, Gender, LedgerType,
)
from bot.i18n import t
from bot.handlers.rabbits import get_user_farm


async def reports_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [InlineKeyboardButton(t(uid, "btn_farm_overview"), callback_data="report:overview")],
        [InlineKeyboardButton(t(uid, "btn_breeding_report"), callback_data="report:breeding")],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    text = t(uid, "reports_menu")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def farm_overview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()

    db = get_db()
    try:
        farm = get_user_farm(db, uid)

        total = db.query(Rabbit).filter(Rabbit.farm_id == farm.id, Rabbit.status != RabbitStatus.archived).count()
        males = db.query(Rabbit).filter(Rabbit.farm_id == farm.id, Rabbit.gender == Gender.male, Rabbit.status == RabbitStatus.active).count()
        females = db.query(Rabbit).filter(Rabbit.farm_id == farm.id, Rabbit.gender == Gender.female, Rabbit.status == RabbitStatus.active).count()
        growing = db.query(Rabbit).filter(Rabbit.farm_id == farm.id, Rabbit.status == RabbitStatus.growing).count()

        pregnancies = db.query(BreedingSession).filter(
            BreedingSession.farm_id == farm.id,
            BreedingSession.status.in_([BreedingStatus.mated, BreedingStatus.confirmed_pregnant])
        ).count()

        nursing = db.query(Litter).filter(
            Litter.farm_id == farm.id,
            Litter.status == LitterStatus.nursing
        ).count()

        cages = db.query(Cage).filter(Cage.farm_id == farm.id).count()
        occupied = db.query(Cage).join(Rabbit, Rabbit.cage_id == Cage.id).filter(
            Cage.farm_id == farm.id
        ).distinct().count()

        text = t(uid, "farm_overview",
                 total=total, males=males, females=females, growing=growing,
                 pregnancies=pregnancies, nursing=nursing,
                 cages=cages, occupied=occupied)
    finally:
        db.close()

    keyboard = [[InlineKeyboardButton(t(uid, "btn_back"), callback_data="menu:reports")]]
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def breeding_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()

    db = get_db()
    try:
        farm = get_user_farm(db, uid)
        sessions = (
            db.query(BreedingSession)
            .filter(BreedingSession.farm_id == farm.id)
            .order_by(BreedingSession.mating_date.desc())
            .limit(20)
            .all()
        )

        if not sessions:
            text = t(uid, "no_active_pregnancies")
        else:
            lines = []
            for s in sessions:
                mother = db.query(Rabbit).get(s.mother_id)
                tag = mother.tag_id if mother else "?"
                alive = ""
                if s.litter:
                    alive = f" | {s.litter.born_alive} alive"
                lines.append(f"{tag} | {s.mating_date} | {s.status.value}{alive}")
            text = "Breeding History:\n" + "\n".join(lines)
    finally:
        db.close()

    keyboard = [[InlineKeyboardButton(t(uid, "btn_back"), callback_data="menu:reports")]]
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
