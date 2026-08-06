# Rabbitry - System Design Document

## 1. Overview

Rabbitry is a self-hosted rabbit farm management system. The primary interface is a Telegram bot supporting Arabic and English. Data is stored in SQLite via SQLAlchemy ORM. Scheduled jobs handle automated notifications.

### Design Goals
- **Zero-cost** - No paid services required (SQLite, Telegram API are free)
- **Self-contained** - Single Python process, no external databases or message queues
- **Telegram-first** - All operations through Telegram bot with inline keyboards
- **Bilingual** - Full Arabic and English support per user
- **Complete lifecycle** - Track rabbits from birth through breeding and offspring

---

## 2. Architecture

```
+-------------------+       +-------------------+       +----------------+
|   Telegram User   | <---> |  Telegram Bot API  | <---> |   Bot Process  |
| (Arabic/English)  |       |  (polling mode)    |       |   (Python)     |
+-------------------+       +-------------------+       +-------+--------+
                                                                |
                                    +---------------------------+---------------------------+
                                    |                           |                           |
                             +------+------+           +--------+--------+         +--------+--------+
                             |  Handlers   |           |  Notification   |         |   Database      |
                             |  (10 modules)|          |  Engine         |         |   (SQLite)      |
                             |             |           |  (APScheduler)  |         |                 |
                             +------+------+           +--------+--------+         +--------+--------+
                                    |                           |                           |
                                    +---------------------------+---------------------------+
                                                                |
                                                     +----------+----------+
                                                     |   SQLAlchemy ORM    |
                                                     |   (10 models)       |
                                                     +---------------------+
```

### Components

| Component | Technology | Purpose |
|-----------|------------|---------|
| Bot Runtime | python-telegram-bot 22+ | Async Telegram bot with ConversationHandler |
| ORM | SQLAlchemy 2.0 | Database abstraction and model definitions |
| Database | SQLite | Persistent storage (single file, zero config) |
| Scheduler | APScheduler (via PTB job_queue) | Timed notification delivery |
| i18n | Custom dict-based | Arabic/English string lookup by user preference |

---

## 3. Data Model

### Entity Relationship Diagram

```
                                    +----------+
                                    |   User   |
                                    |----------|
                                    | id (PK)  |
                                    | tg_id    |
                                    | language |
                                    +----+-----+
                                         |
                                         | 1:N
                                         v
                                    +----------+
                                    |   Farm   |
                                    |----------|
                                    | id (PK)  |
                                    | user_id  |
                                    | name     |
                                    +----+-----+
                                         |
                    +--------------------+--------------------+-------------------+
                    |                    |                    |                   |
                    v                    v                    v                   v
              +-----------+     +----------------+    +-------------+   +---------------+
              |   Cage    |     |    Rabbit      |    | LedgerEntry |   | Notification  |
              |-----------|     |----------------|    |-------------|   |---------------|
              | id (PK)   |     | id (PK)        |    | id (PK)     |   | id (PK)       |
              | farm_id   |     | farm_id        |    | farm_id     |   | farm_id       |
              | label     |     | cage_id (FK)   |    | type        |   | tg_id         |
              | zone      |     | parent_litter  |    | category    |   | notif_type    |
              +-----------+     | tag_id         |    | amount      |   | message       |
                    ^           | gender         |    +-------------+   +---------------+
                    |           | breed          |
                    |           | status         |
                    +-----------| weight_kg      |
                  cage_id (FK)  | birth_date     |
                                +-------+--------+
                                        |
                        +---------------+---------------+
                        |                               |
                        v                               v
                +------------------+          +------------------+
                | BreedingSession  |          |  HealthRecord    |
                |------------------|          |------------------|
                | id (PK)          |          | id (PK)          |
                | farm_id          |          | rabbit_id (FK)   |
                | mother_id (FK)   |          | record_type      |
                | father_id (FK)   |          | description      |
                | mating_date      |          | medication       |
                | expected_delivery|          | next_due_date    |
                | status           |          +------------------+
                +--------+---------+
                         |
                         | 1:1
                         v
                   +------------+              +------------------+
                   |   Litter   |              |    WeightLog     |
                   |------------|              |------------------|
                   | id (PK)    |              | id (PK)          |
                   | bs_id (FK) |              | rabbit_id (FK)   |
                   | born_alive |              | litter_id (FK)   |
                   | born_dead  |              | weight_kg        |
                   | weaned_cnt |              | recorded_date    |
                   | status     |              +------------------+
                   +-----+------+
                         |
                         | 1:N (offspring)
                         v
                      Rabbit.parent_litter_id
```

### Key Relationships

- **User -> Farm**: 1:N (one user can have multiple farms)
- **Farm -> Cage**: 1:N
- **Cage -> Rabbit**: 1:N (a cage holds multiple rabbits)
- **Rabbit -> BreedingSession**: 1:N as mother or father
- **BreedingSession -> Litter**: 1:1
- **Litter -> Rabbit (offspring)**: 1:N via `parent_litter_id`
- **Rabbit -> HealthRecord**: 1:N
- **Rabbit -> WeightLog**: 1:N

### State Machines

**Rabbit Status:**
```
active --> growing --> sold
  |                    |
  +----> deceased <----+
  |
  +----> archived
```

**Breeding Status:**
```
mated --> confirmed_pregnant --> delivered
  |            |
  |            +--> (continues to delivered)
  |
  +--> confirmed_not_pregnant (end)
  +--> failed (end)
  +--> cancelled (end)
```

**Litter Status:**
```
nursing --> weaned --> sold
  |
  +--> partial_loss
```

---

## 4. Module Design

### 4.1 Bot Core (main.py)

Responsibilities:
- Initialize database
- Register all ConversationHandlers and CallbackQueryHandlers
- Set up APScheduler jobs for notifications
- Route main menu callbacks to sub-module menus

Handler registration order matters: ConversationHandlers are registered first (they match specific patterns), then a catch-all CallbackQueryHandler for menu routing.

### 4.2 Internationalization (bot/i18n.py)

Simple key-value dictionary approach:
- `STRINGS["ar"][key]` and `STRINGS["en"][key]`
- `t(user_id, key, **kwargs)` - looks up user's language, returns formatted string
- `set_lang(user_id, lang)` / `get_lang(user_id)` - per-user language toggle
- Default language: Arabic

### 4.3 Rabbit Management (handlers/rabbits.py)

Core CRUD operations:
- **Add Rabbit**: 5-step ConversationHandler (tag -> gender -> breed -> birth_date -> weight)
- **List Rabbits**: Paginated display (10/page) with status emojis and navigation buttons
- **View Rabbit**: Lookup by tag, show full profile with computed age
- **Delete Rabbit**: Lookup + confirmation inline keyboard

Key helper: `get_user_farm(session, telegram_id)` - auto-creates User + Farm on first interaction.

### 4.4 Breeding Lifecycle (handlers/breeding.py)

Four ConversationHandlers for the breeding cycle:

1. **Mating**: mother tag -> father tag -> date -> creates BreedingSession
2. **Birth**: mother tag -> born alive -> born dead -> updates session, creates Litter
3. **Weaning**: mother tag -> weaned count -> updates litter, creates offspring Rabbits
4. **Pregnancy Check**: mother tag -> yes/no -> updates session status

Plus two query handlers:
- **Active Pregnancies**: list all mated/confirmed_pregnant sessions with countdown
- **Breeding History**: last 20 sessions with status and born_alive

### 4.5 Health Records (handlers/health.py)

Two record types:
- **Vaccination**: rabbit tag -> vaccine name -> next dose date -> saves HealthRecord
- **Treatment**: rabbit tag -> description -> medication -> saves HealthRecord
- **History**: rabbit tag -> list last 20 records

### 4.6 Financial Ledger (handlers/finance.py)

- **Income**: amount -> category (Sales/Other) -> description
- **Expense**: amount -> category (Feed/Medicine/Utility/Labor/Equipment/Other) -> description
- **Summary**: This month's total income, expenses, net P&L

### 4.7 Weight Tracking (handlers/weight.py)

- **Log Weight**: rabbit tag -> weight in kg -> saves WeightLog + updates rabbit.weight_kg
- **History**: rabbit tag -> chronological weight list

### 4.8 Pedigree (handlers/pedigree.py)

- **Pedigree Tree**: Follows `parent_litter_id -> Litter -> BreedingSession -> mother/father` recursively up to 3 generations. Renders as indented text tree.
- **Offspring List**: Finds all breeding sessions where rabbit is mother/father, lists offspring per litter.

### 4.9 Notification Engine (bot/notifications.py)

Runs on APScheduler via python-telegram-bot's job_queue:
- **Every 2 hours**: Check for kindling, weaning, pregnancy check, re-mate, vaccination alerts
- **Daily at 8 PM**: Send farm summary to all users

Each alert type checks for relevant dates and sends a Telegram message. Sent notifications are logged to the `notifications` table to prevent duplicates.

### 4.10 Reports (handlers/reports.py)

- **Farm Overview**: Total rabbits (by gender/status), active pregnancies, nursing litters, cage occupancy
- **Breeding Report**: Last 20 breeding sessions with status and outcome

---

## 5. Conversation Flow

All data entry uses python-telegram-bot's ConversationHandler pattern:

```
User taps button (CallbackQuery)
  -> entry_point triggers first question
  -> User types answer (MessageHandler)
  -> Handler validates, stores in context.user_data
  -> Next question...
  -> Final handler saves to database
  -> ConversationHandler.END

At any point:
  /cancel -> abort and return to menu
  /skip -> skip optional fields
```

State numbers are namespaced to avoid conflicts:
- Rabbits: 0-7
- Breeding: 0-9 (separate ConversationHandlers)
- Health: 100-106
- Finance: 200-205
- Weight: 300-302
- Pedigree: 400-401

---

## 6. Security Considerations

- **User isolation**: Each user gets their own Farm. All queries filter by `farm_id`.
- **Input validation**: All numeric inputs are validated before database operations.
- **Date validation**: Dates are parsed with `date.fromisoformat()` with error handling.
- **SQL injection**: Not possible - SQLAlchemy ORM with parameterized queries.
- **No secrets in code**: Bot token comes from environment variable.

---

## 7. Scaling Considerations

Current design handles a single farm with ~200 rabbits easily on SQLite. For larger deployments:

| Concern | Current | Future Option |
|---------|---------|---------------|
| Database | SQLite | PostgreSQL (change connection string) |
| Bot hosting | Local machine | Docker container, VPS, Railway |
| Multi-user | Single farm per user | Already supported by data model |
| Notifications | In-process scheduler | Celery + Redis for distributed |
| Backups | Copy rabbitry.db file | pg_dump or automated S3 backup |

---

## 8. Deployment Options

### Local (Development)
```bash
export TELEGRAM_BOT_TOKEN="your-token"
python main.py
```

### Docker
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install python-telegram-bot[job-queue] sqlalchemy aiosqlite flask pillow qrcode apscheduler
CMD ["python", "main.py"]
```

### systemd Service (Linux VPS)
```ini
[Unit]
Description=Rabbitry Telegram Bot
After=network.target

[Service]
User=rabbitry
WorkingDirectory=/opt/rabbitry
Environment=TELEGRAM_BOT_TOKEN=your-token
ExecStart=/opt/rabbitry/.venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 9. Future Enhancements

- [ ] Photo upload for rabbit profiles
- [ ] QR code generation for cage labels
- [ ] Web dashboard (Flask) for visual reports and charts
- [ ] Export pedigree certificates as PDF
- [ ] Multi-farm management per user
- [ ] Natural language parsing with Gemini AI
- [ ] IoT sensor integration (temperature, humidity)
- [ ] Breed standard comparison and scoring
