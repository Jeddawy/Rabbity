# Rabbitry Setup Guide

Step-by-step guide to get the Rabbitry bot running.

---

## Prerequisites

- Python 3.10 or newer
- A Telegram account
- Terminal / command line access

---

## Step 1: Create Your Telegram Bot

1. Open Telegram on your phone or desktop
2. Search for **@BotFather** and start a chat
3. Send: `/newbot`
4. Choose a name: e.g., `My Rabbitry`
5. Choose a username: e.g., `my_rabbitry_bot` (must end in `bot`)
6. BotFather will reply with your **API token**
7. **Copy the token** - you'll need it in Step 3

Optional: Send `/setdescription` to BotFather to add a description for your bot.

---

## Step 2: Install Dependencies

```bash
# Navigate to the project
cd /path/to/Rabbitry

# Create a virtual environment
python3 -m venv .venv

# Activate it
source .venv/bin/activate      # macOS / Linux
# .venv\Scripts\activate       # Windows

# Install packages
pip install python-telegram-bot[job-queue] sqlalchemy aiosqlite flask jinja2 pillow qrcode apscheduler
```

---

## Step 3: Set Your Bot Token

### Option A: Environment Variable (recommended)

```bash
export TELEGRAM_BOT_TOKEN="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
```

Add to your `~/.bashrc` or `~/.zshrc` to persist across sessions.

### Option B: .env File

```bash
cp .env.example .env
```

Edit `.env` and paste your token:
```
TELEGRAM_BOT_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
```

Then load it before running:
```bash
export $(cat .env | xargs)
```

---

## Step 4: Run the Bot

```bash
python main.py
```

You should see:
```
INFO - Database initialized
INFO - Starting Rabbitry Bot...
```

The database file `rabbitry.db` is created automatically in the project folder.

---

## Step 5: Test It

1. Open Telegram
2. Search for your bot by its username
3. Send `/start`
4. You should see the welcome message and main menu

### Quick Test Sequence

```
/start                     -> Welcome + main menu
Tap "Rabbits"              -> Rabbit management menu
Tap "Add Rabbit"           -> Start adding
Type: F1                   -> Tag ID
Tap: Female                -> Gender
Type: Rex                  -> Breed
/skip                      -> Skip birth date
Type: 3.5                  -> Weight in KG
-> "Rabbit F1 added successfully!"

Tap "Breeding"             -> Breeding menu
Tap "New Mating"           -> Start mating flow
Type: F1                   -> Mother tag
/skip                      -> Skip father
Type: today                -> Mating date
-> "Mating recorded! Expected delivery: ..."
```

### Switch to Arabic

```
/lang                      -> Switches to Arabic
```

---

## Step 6: Keep It Running

### On macOS/Linux (background process)

```bash
nohup python main.py > rabbitry.log 2>&1 &
```

### With screen/tmux

```bash
tmux new -s rabbitry
python main.py
# Ctrl+B then D to detach
# tmux attach -t rabbitry to reattach
```

### With Docker

```bash
# Build
docker build -t rabbitry .
# Run
docker run -d --name rabbitry \
  -e TELEGRAM_BOT_TOKEN="your-token" \
  -v rabbitry-data:/app \
  rabbitry
```

### On a VPS (systemd)

See the systemd service file in `docs/SYSTEM_DESIGN.md`.

---

## Backup

The entire database is a single file: `rabbitry.db`

```bash
# Simple backup
cp rabbitry.db rabbitry_backup_$(date +%Y%m%d).db
```

---

## Troubleshooting

### "Error: Set TELEGRAM_BOT_TOKEN environment variable"
Your token is not set. See Step 3.

### Bot doesn't respond
- Check that `main.py` is running without errors
- Make sure your token is correct
- Try sending `/start` again

### "Rabbit not found"
Tags are case-sensitive in some handlers. The breeding module converts to uppercase automatically, but try matching the exact case you used when adding.

### Database issues
Delete `rabbitry.db` and restart to get a fresh database. All data will be lost.

---

## File Locations

| File | Purpose |
|------|---------|
| `rabbitry.db` | Your data (auto-created) |
| `.env` | Your bot token (create from `.env.example`) |
| `main.py` | Run this to start the bot |
| `config.py` | Breeding constants (gestation days, etc.) |
