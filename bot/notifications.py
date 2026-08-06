import logging
from datetime import date, datetime, timedelta

from database import (
    get_db, BreedingSession, Litter, Rabbit, HealthRecord, LedgerEntry,
    Notification, NotificationType, BreedingStatus, LitterStatus, RabbitStatus,
    LedgerType, Farm, User,
)
from bot.i18n import t
from config import GESTATION_DAYS, PREGNANCY_CHECK_DAY, REMATE_AFTER_WEANING_DAYS

logger = logging.getLogger(__name__)


async def check_and_send_notifications(bot):
    """Main notification loop - call this from APScheduler."""
    db = get_db()
    try:
        today = date.today()
        await _check_kindling_alerts(db, bot, today)
        await _check_weaning_alerts(db, bot, today)
        await _check_pregnancy_checks(db, bot, today)
        await _check_remate_reminders(db, bot, today)
        await _check_vaccination_reminders(db, bot, today)
    except Exception as e:
        logger.error(f"Notification error: {e}")
    finally:
        db.close()


async def send_daily_summary(bot):
    """Send daily summary to all users."""
    db = get_db()
    try:
        users = db.query(User).all()
        today = date.today()

        for user in users:
            farms = db.query(Farm).filter(Farm.user_id == user.id).all()
            for farm in farms:
                total = db.query(Rabbit).filter(
                    Rabbit.farm_id == farm.id,
                    Rabbit.status.in_([RabbitStatus.active, RabbitStatus.growing])
                ).count()

                pregnancies = db.query(BreedingSession).filter(
                    BreedingSession.farm_id == farm.id,
                    BreedingSession.status.in_([BreedingStatus.mated, BreedingStatus.confirmed_pregnant])
                ).count()

                nursing = db.query(Litter).filter(
                    Litter.farm_id == farm.id,
                    Litter.status == LitterStatus.nursing
                ).count()

                income = db.query(LedgerEntry).filter(
                    LedgerEntry.farm_id == farm.id,
                    LedgerEntry.entry_type == LedgerType.income,
                    LedgerEntry.recorded_at == today
                ).with_entities(db.query(LedgerEntry.amount)).all()
                total_income = sum(e[0] for e in income) if income else 0

                expenses = db.query(LedgerEntry).filter(
                    LedgerEntry.farm_id == farm.id,
                    LedgerEntry.entry_type == LedgerType.expense,
                    LedgerEntry.recorded_at == today
                ).with_entities(db.query(LedgerEntry.amount)).all()
                total_expenses = sum(e[0] for e in expenses) if expenses else 0

                text = t(user.telegram_id, "notif_daily_summary",
                         total=total, pregnancies=pregnancies, nursing=nursing,
                         income=total_income, expenses=total_expenses)

                try:
                    await bot.send_message(chat_id=user.telegram_id, text=text)
                except Exception as e:
                    logger.error(f"Failed to send summary to {user.telegram_id}: {e}")
    finally:
        db.close()


async def _check_kindling_alerts(db, bot, today):
    """Alert 7 days and 3 days before expected delivery."""
    for days_before in [7, 3, 1]:
        target_date = today + timedelta(days=days_before)
        sessions = db.query(BreedingSession).filter(
            BreedingSession.expected_delivery == target_date,
            BreedingSession.status.in_([BreedingStatus.mated, BreedingStatus.confirmed_pregnant])
        ).all()

        for session in sessions:
            mother = db.query(Rabbit).get(session.mother_id)
            if not mother:
                continue
            farm = db.query(Farm).get(session.farm_id)
            user = db.query(User).get(farm.user_id) if farm else None
            if not user:
                continue

            already_sent = db.query(Notification).filter(
                Notification.farm_id == farm.id,
                Notification.notif_type == NotificationType.kindling_alert,
                Notification.scheduled_at == datetime.combine(today, datetime.min.time()),
                Notification.is_sent == True,
            ).first()
            if already_sent:
                continue

            text = t(user.telegram_id, "notif_kindling",
                     tag=mother.tag_id, days=days_before, date=str(target_date))
            try:
                await bot.send_message(chat_id=user.telegram_id, text=text)
                notif = Notification(
                    farm_id=farm.id, telegram_id=user.telegram_id,
                    notif_type=NotificationType.kindling_alert,
                    message=text, is_sent=True,
                    scheduled_at=datetime.now(), sent_at=datetime.now()
                )
                db.add(notif)
                db.commit()
            except Exception as e:
                logger.error(f"Kindling alert failed: {e}")


async def _check_weaning_alerts(db, bot, today):
    """Alert 3 days and 1 day before expected weaning."""
    for days_before in [3, 1]:
        target_date = today + timedelta(days=days_before)
        litters = db.query(Litter).filter(
            Litter.expected_weaning == target_date,
            Litter.status == LitterStatus.nursing
        ).all()

        for litter in litters:
            session = db.query(BreedingSession).get(litter.breeding_session_id)
            if not session:
                continue
            mother = db.query(Rabbit).get(session.mother_id)
            farm = db.query(Farm).get(litter.farm_id)
            user = db.query(User).get(farm.user_id) if farm else None
            if not user or not mother:
                continue

            text = t(user.telegram_id, "notif_weaning",
                     tag=mother.tag_id, days=days_before, date=str(target_date))
            try:
                await bot.send_message(chat_id=user.telegram_id, text=text)
                notif = Notification(
                    farm_id=farm.id, telegram_id=user.telegram_id,
                    notif_type=NotificationType.weaning_alert,
                    message=text, is_sent=True,
                    scheduled_at=datetime.now(), sent_at=datetime.now()
                )
                db.add(notif)
                db.commit()
            except Exception as e:
                logger.error(f"Weaning alert failed: {e}")


async def _check_pregnancy_checks(db, bot, today):
    """Remind for pregnancy check on day 10 after mating."""
    check_date = today
    sessions = db.query(BreedingSession).filter(
        BreedingSession.status == BreedingStatus.mated,
    ).all()

    for session in sessions:
        if session.mating_date + timedelta(days=PREGNANCY_CHECK_DAY) != today:
            continue

        mother = db.query(Rabbit).get(session.mother_id)
        farm = db.query(Farm).get(session.farm_id)
        user = db.query(User).get(farm.user_id) if farm else None
        if not user or not mother:
            continue

        text = t(user.telegram_id, "notif_pregnancy_check",
                 tag=mother.tag_id, date=str(session.mating_date))
        try:
            await bot.send_message(chat_id=user.telegram_id, text=text)
            notif = Notification(
                farm_id=farm.id, telegram_id=user.telegram_id,
                notif_type=NotificationType.pregnancy_check,
                message=text, is_sent=True,
                scheduled_at=datetime.now(), sent_at=datetime.now()
            )
            db.add(notif)
            db.commit()
        except Exception as e:
            logger.error(f"Pregnancy check alert failed: {e}")


async def _check_remate_reminders(db, bot, today):
    """Remind to re-mate 7 days after weaning."""
    litters = db.query(Litter).filter(
        Litter.status == LitterStatus.weaned,
        Litter.weaning_date != None,
    ).all()

    for litter in litters:
        remate_date = litter.weaning_date + timedelta(days=REMATE_AFTER_WEANING_DAYS)
        if remate_date != today:
            continue

        session = db.query(BreedingSession).get(litter.breeding_session_id)
        if not session:
            continue
        mother = db.query(Rabbit).get(session.mother_id)
        farm = db.query(Farm).get(litter.farm_id)
        user = db.query(User).get(farm.user_id) if farm else None
        if not user or not mother:
            continue

        days_since = (today - litter.weaning_date).days
        text = t(user.telegram_id, "notif_remate",
                 tag=mother.tag_id, days=days_since)
        try:
            await bot.send_message(chat_id=user.telegram_id, text=text)
            notif = Notification(
                farm_id=farm.id, telegram_id=user.telegram_id,
                notif_type=NotificationType.remating_reminder,
                message=text, is_sent=True,
                scheduled_at=datetime.now(), sent_at=datetime.now()
            )
            db.add(notif)
            db.commit()
        except Exception as e:
            logger.error(f"Remate reminder failed: {e}")


async def _check_vaccination_reminders(db, bot, today):
    """Remind for vaccinations due today or tomorrow."""
    for days_before in [1, 0]:
        target = today + timedelta(days=days_before)
        records = db.query(HealthRecord).filter(
            HealthRecord.next_due_date == target,
        ).all()

        for record in records:
            rabbit = db.query(Rabbit).get(record.rabbit_id)
            if not rabbit:
                continue
            farm = db.query(Farm).get(rabbit.farm_id)
            user = db.query(User).get(farm.user_id) if farm else None
            if not user:
                continue

            text = t(user.telegram_id, "notif_vaccination",
                     tag=rabbit.tag_id, vaccine=record.description, date=str(target))
            try:
                await bot.send_message(chat_id=user.telegram_id, text=text)
            except Exception as e:
                logger.error(f"Vaccination reminder failed: {e}")
