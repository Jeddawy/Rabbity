# Phase 2 Setup Guide — Agentic Brain

## Prerequisites
- Phase 1 deployed (schema.sql + seed.sql + cron_setup.sql)
- Your Telegram ID set in the `user` table

---

## Step 1: Create Telegram Bot

1. Open Telegram, search for **@BotFather**
2. Send `/newbot`
3. Choose a name: `Rabbitry Farm Bot`
4. Choose a username: `rabbitry_farm_bot` (must end in `bot`)
5. Copy the **API token** — you'll need it for n8n and Edge Functions

---

## Step 2: Install n8n (Docker on Mac)

```bash
# Pull and run n8n
docker run -d \
  --name n8n \
  -p 5678:5678 \
  -v n8n_data:/home/node/.n8n \
  -e SUPABASE_URL=https://YOUR_PROJECT.supabase.co \
  -e SUPABASE_ANON_KEY=your_anon_key \
  n8nio/n8n
```

Open http://localhost:5678 in your browser.

---

## Step 3: Configure n8n Credentials

In n8n, go to **Settings → Credentials** and create:

### 3.1 Telegram API
- Type: `Telegram`
- API Token: paste your BotFather token

### 3.2 Supabase API Key
- Type: `Header Auth`
- Header Name: `apikey`
- Header Value: your Supabase anon key
- Also add header: `Authorization: Bearer YOUR_ANON_KEY`

### 3.3 Google Gemini API
- Type: `Google Gemini`
- API Key: get from https://aistudio.google.com/apikey (free)

---

## Step 4: Import Workflow

1. In n8n, go to **Workflows → Import from File**
2. Select `n8n/rabbitry_bot_workflow.json`
3. Update credential references in each node (click each node, select your credentials)
4. Activate the workflow (toggle in top-right)

---

## Step 5: Deploy Edge Functions

### 5.1 Set Supabase secrets

In Supabase Dashboard → Settings → Edge Functions → Secrets:
```
TELEGRAM_BOT_TOKEN=your_bot_token_here
```

### 5.2 Deploy via Supabase CLI

```bash
# Install Supabase CLI (if not installed)
brew install supabase/tap/supabase

# Login
supabase login

# Link to your project
supabase link --project-ref YOUR_PROJECT_REF

# Deploy Edge Functions
supabase functions deploy process-breeding
supabase functions deploy send-telegram-alert
```

---

## Step 6: Run Helper SQL

In Supabase SQL Editor, run `supabase/helpers.sql` — this creates the functions that n8n calls.

---

## Step 7: Update pg_cron to Call Edge Function

In Supabase SQL Editor, add this to trigger the alert sender after generating alerts:

```sql
-- Add a cron job to send notifications via Edge Function
-- Runs 5 minutes after alert generation (6:05 AM UTC)
SELECT cron.schedule(
    'send-alerts',
    '5 6 * * *',
    $$
    SELECT net.http_post(
        url := current_setting('app.settings.supabase_url') || '/functions/v1/send-telegram-alert',
        headers := jsonb_build_object(
            'Authorization', 'Bearer ' || current_setting('app.settings.service_role_key'),
            'Content-Type', 'application/json'
        ),
        body := '{}'::jsonb
    );
    $$
);
```

---

## Step 8: Test!

Send these messages to your bot:

| Message | Expected Result |
|---|---|
| `"buy 500 KG food for 10000"` | ✅ Ledger entry: expense, feed, 10000 EGP, 20/kg |
| `"sold 50 kg 110 per kilo 30 rabbit"` | ✅ Ledger entry: income, sales, 5500 EGP |
| `"mating 1A today"` | ✅ Breeding session created, delivery in 31 days |
| `"1A gave birth to 8 today"` | ✅ Litter created, weaning in 30 days |
| `"got 8 kids from 1A"` | ✅ 8 offspring created, re-mating reminder |
| `"bought medicine for 500"` | ✅ Ledger: expense, medicine, 500 EGP |
| `"cleaned the farm"` | ❓ Bot asks: "How much did you pay?" |
