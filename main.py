#!/usr/bin/env python3
"""Rabbitry Management System - Telegram Bot"""

import logging
import sys

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, Defaults,
)

from config import BOT_TOKEN
from database import init_db
from bot.i18n import t, get_lang, set_lang
from bot.handlers.rabbits import (
    rabbit_menu, add_rabbit_conv, list_rabbits, view_rabbit_conv,
    delete_rabbit_conv,
)
from bot.handlers.cages import cage_menu, add_cage_conv, list_cages
from bot.handlers.breeding import (
    breeding_menu, mating_conv, birth_conv, weaning_conv,
    pregnancy_check_conv, active_pregnancies, breeding_history,
)
from bot.handlers.health import (
    health_menu, vaccination_conv, treatment_conv, health_history_conv,
)
from bot.handlers.finance import (
    finance_menu, income_conv, expense_conv, financial_summary,
)
from bot.handlers.weight import weight_menu, log_weight_conv, weight_history_conv
from bot.handlers.pedigree import pedigree_menu, view_pedigree_conv, view_offspring_conv
from bot.handlers.reports import reports_menu, farm_overview, breeding_report
from bot.notifications import check_and_send_notifications, send_daily_summary

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.message.reply_text(t(uid, "welcome"))
    await show_main_menu(update, context)


async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    keyboard = [
        [
            InlineKeyboardButton(t(uid, "btn_rabbits"), callback_data="menu:rabbits"),
            InlineKeyboardButton(t(uid, "btn_breeding"), callback_data="menu:breeding"),
        ],
        [
            InlineKeyboardButton(t(uid, "btn_health"), callback_data="menu:health"),
            InlineKeyboardButton(t(uid, "btn_finance"), callback_data="menu:finance"),
        ],
        [
            InlineKeyboardButton(t(uid, "btn_weight"), callback_data="menu:weight"),
            InlineKeyboardButton(t(uid, "btn_pedigree"), callback_data="menu:pedigree"),
        ],
        [
            InlineKeyboardButton(t(uid, "btn_cages"), callback_data="menu:cages"),
            InlineKeyboardButton(t(uid, "btn_reports"), callback_data="menu:reports"),
        ],
        [
            InlineKeyboardButton(t(uid, "btn_settings"), callback_data="menu:settings"),
        ],
    ]
    text = t(uid, "main_menu")
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            text, reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        await update.message.reply_text(
            text, reply_markup=InlineKeyboardMarkup(keyboard)
        )


async def lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    current = get_lang(uid)
    new_lang = "en" if current == "ar" else "ar"
    set_lang(uid, new_lang)
    await update.message.reply_text(t(uid, "lang_switched"))
    await show_main_menu(update, context)


async def settings_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if update.callback_query:
        await update.callback_query.answer()

    current = get_lang(uid)
    lang_label = "English" if current == "ar" else "Arabic"
    keyboard = [
        [InlineKeyboardButton(f"Switch to {lang_label}", callback_data="settings:lang")],
        [InlineKeyboardButton(t(uid, "btn_back"), callback_data="main_menu")],
    ]
    text = t(uid, "btn_settings")
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def toggle_lang_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.callback_query.answer()
    current = get_lang(uid)
    new_lang = "en" if current == "ar" else "ar"
    set_lang(uid, new_lang)
    await update.callback_query.edit_message_text(t(uid, "lang_switched"))
    await show_main_menu(update, context)


async def menu_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Route main menu callbacks to sub-menus."""
    query = update.callback_query
    data = query.data

    if data == "main_menu":
        await show_main_menu(update, context)
    elif data == "menu:rabbits":
        await rabbit_menu(update, context)
    elif data == "menu:breeding":
        await breeding_menu(update, context)
    elif data == "menu:health":
        await health_menu(update, context)
    elif data == "menu:finance":
        await finance_menu(update, context)
    elif data == "menu:weight":
        await weight_menu(update, context)
    elif data == "menu:pedigree":
        await pedigree_menu(update, context)
    elif data == "menu:cages":
        await cage_menu(update, context)
    elif data == "menu:reports":
        await reports_menu(update, context)
    elif data == "menu:settings":
        await settings_menu(update, context)
    elif data == "settings:lang":
        await toggle_lang_callback(update, context)
    # Report sub-routes
    elif data == "report:overview":
        await farm_overview(update, context)
    elif data == "report:breeding":
        await breeding_report(update, context)
    # Breeding sub-routes
    elif data == "breeding:active":
        await active_pregnancies(update, context)
    elif data == "breeding:history":
        await breeding_history(update, context)
    # Finance sub-routes
    elif data == "finance_summary":
        await financial_summary(update, context)
    # Rabbit list pagination
    elif data.startswith("rabbit:list:"):
        await list_rabbits(update, context)
    # Cage list
    elif data == "cage:list":
        await list_cages(update, context)


async def setup_jobs(app: Application):
    """Set up scheduled notification jobs."""
    job_queue = app.job_queue
    # Check notifications every 2 hours
    job_queue.run_repeating(
        lambda ctx: check_and_send_notifications(ctx.bot),
        interval=7200,
        first=60,
    )
    # Daily summary at 8 PM
    from datetime import time
    job_queue.run_daily(
        lambda ctx: send_daily_summary(ctx.bot),
        time=time(hour=20, minute=0),
    )


def main():
    if not BOT_TOKEN:
        print("Error: Set TELEGRAM_BOT_TOKEN environment variable")
        sys.exit(1)

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Build application
    app = Application.builder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("lang", lang_command))
    app.add_handler(CommandHandler("menu", lambda u, c: show_main_menu(u, c)))

    # Conversation handlers (order matters - add before generic callback handler)
    app.add_handler(add_rabbit_conv)
    app.add_handler(view_rabbit_conv)
    app.add_handler(delete_rabbit_conv)
    app.add_handler(add_cage_conv)
    app.add_handler(mating_conv)
    app.add_handler(birth_conv)
    app.add_handler(weaning_conv)
    app.add_handler(pregnancy_check_conv)
    app.add_handler(vaccination_conv)
    app.add_handler(treatment_conv)
    app.add_handler(health_history_conv)
    app.add_handler(income_conv)
    app.add_handler(expense_conv)
    app.add_handler(log_weight_conv)
    app.add_handler(weight_history_conv)
    app.add_handler(view_pedigree_conv)
    app.add_handler(view_offspring_conv)

    # Generic menu router (catch-all for inline keyboard navigation)
    app.add_handler(CallbackQueryHandler(menu_router))

    # Set up scheduled jobs
    app.post_init = setup_jobs

    # Run
    logger.info("Starting Rabbitry Bot...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
