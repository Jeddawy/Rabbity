# Rabbitry - Rabbit Farm Management System

A complete, self-hosted rabbit farm management system operated through a Telegram bot with full Arabic/English bilingual support.

## Features

| Module | Description |
|--------|-------------|
| **Rabbit Registry** | Add/view/list/delete rabbits with tag ID, gender, breed, weight, cage assignment |
| **Cage Management** | Organize cages by zone (production, fattening, quarantine) with occupancy tracking |
| **Breeding Lifecycle** | Full cycle: Mating -> Pregnancy Check (day 10) -> Birth -> Weaning -> Re-mate |
| **Litter & Offspring** | Track born alive/dead, weaning counts, auto-create offspring records |
| **Pedigree & Lineage** | 3-generation pedigree tree, offspring listing per parent |
| **Health Records** | Vaccinations with next-dose reminders, treatment/illness logs |
| **Financial Ledger** | Income/expense tracking by category, monthly P&L summary |
| **Weight Tracking** | Log weights over time, auto-update rabbit's current weight |
| **Notifications** | Automated Telegram alerts for births, weaning, re-mating, vaccinations |
| **Reports** | Farm overview, breeding history, financial summaries |
| **Bilingual** | Full Arabic + English support, switchable per user |

## Tech Stack

- **Python 3.10+** - Core runtime
- **python-telegram-bot 22+** - Telegram Bot API
- **SQLAlchemy** - ORM with SQLite (zero config)
- **APScheduler** - Scheduled notification jobs
- **SQLite** - Database (no external service needed)

## Quick Start

### 1. Create a Telegram Bot

1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot`
3. Follow the prompts to name your bot
4. Copy the **API token** (looks like `123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11`)

### 2. Clone & Setup

```bash
cd /path/to/Rabbitry

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install python-telegram-bot[job-queue] sqlalchemy aiosqlite flask jinja2 pillow qrcode apscheduler
```

### 3. Configure

```bash
# Set your bot token
export TELEGRAM_BOT_TOKEN="your-bot-token-here"
```

Or create a `.env` file (see `.env.example`).

### 4. Run

```bash
python main.py
```

The bot will:
- Create the SQLite database automatically (`rabbitry.db`)
- Start polling for Telegram messages
- Set up scheduled notification jobs

### 5. Use

Open your bot in Telegram and send `/start`. You'll see the main menu:

```
Main Menu - Choose an option:
[Rabbits]  [Breeding]
[Health]   [Finance]
[Weight]   [Pedigree]
[Cages]    [Reports]
[Settings]
```

## Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message + main menu |
| `/menu` | Show main menu |
| `/lang` | Toggle Arabic/English |
| `/cancel` | Cancel current operation |
| `/skip` | Skip optional fields |

## Breeding Lifecycle

The system tracks the complete rabbit breeding cycle:

```
Mating (Day 0)
  |
  +-- Pregnancy Check (Day 10)
  |     |-- Confirmed -> continues
  |     +-- Negative -> session cancelled
  |
  +-- Birth (Day 31)
  |     |-- Record alive/dead counts
  |     +-- Create litter record
  |
  +-- Weaning (Day 61)
  |     |-- Record weaned count
  |     +-- Auto-create offspring rabbits
  |
  +-- Re-mate Reminder (Day 68)
        +-- 7 days after weaning
```

## Automated Notifications

The bot sends automated Telegram alerts:

| Alert | When |
|-------|------|
| Kindling | 7, 3, 1 days before expected birth |
| Weaning | 3, 1 days before expected weaning |
| Re-mating | 7 days after weaning |
| Pregnancy Check | Day 10 after mating |
| Vaccination | 1, 0 days before next dose |
| Daily Summary | Every day at 8 PM |

## Project Structure

```
Rabbitry/
  main.py              # Entry point - bot setup and handler wiring
  config.py            # Configuration and constants
  database.py          # SQLAlchemy models and DB setup
  bot/
    i18n.py            # Arabic/English translations
    notifications.py   # Scheduled alert engine
    handlers/
      rabbits.py       # Rabbit CRUD + get_user_farm helper
      cages.py         # Cage management
      breeding.py      # Full breeding lifecycle
      health.py        # Vaccinations and treatments
      finance.py       # Income/expense ledger
      weight.py        # Weight logging and history
      pedigree.py      # Pedigree tree and offspring
      reports.py       # Farm overview and reports
```

## Database Schema

The system uses 10 tables:

| Table | Purpose |
|-------|---------|
| `users` | Telegram users with language preference |
| `farms` | Farm records (1 per user by default) |
| `cages` | Cage inventory with zone classification |
| `rabbits` | Rabbit registry with lineage links |
| `breeding_sessions` | Mating records with pregnancy tracking |
| `litters` | Birth/weaning records |
| `health_records` | Vaccination and treatment logs |
| `weight_logs` | Weight measurements over time |
| `ledger_entries` | Financial income/expense records |
| `notifications` | Sent notification audit log |

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | (required) | Your Telegram bot API token |
| `DATABASE_URL_SYNC` | `sqlite:///rabbitry.db` | SQLAlchemy database URL |
| `WEB_HOST` | `0.0.0.0` | Web dashboard host |
| `WEB_PORT` | `5000` | Web dashboard port |

Breeding constants (in `config.py`):

| Constant | Default | Description |
|----------|---------|-------------|
| `GESTATION_DAYS` | 31 | Rabbit gestation period |
| `WEANING_DAYS` | 30 | Days from birth to weaning |
| `PREGNANCY_CHECK_DAY` | 10 | Day to check pregnancy |
| `REMATE_AFTER_WEANING_DAYS` | 7 | Days after weaning to re-mate |

## License

Open source. Use freely for your rabbit farm.
