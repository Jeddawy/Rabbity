# 🐇 Rabbitry — Complete User Guide

> From setting up your farm to managing the full breeding lifecycle via Telegram.

---

## 📋 Table of Contents

1. [Set Up Your Farm](#1-set-up-your-farm)
2. [Mate a Rabbit](#2-mate-a-rabbit)
3. [Pregnancy Period (31 Days)](#3-pregnancy-period)
4. [Birth Day](#4-birth-day)
5. [Nursing Period (30 Days)](#5-nursing-period)
6. [Weaning & Separating Offspring](#6-weaning--separating-offspring)
7. [Re-Mating After Weaning](#7-re-mating-after-weaning)
8. [Financial Logging](#8-financial-logging)
9. [Notification Timeline](#9-notification-timeline)

---

## 1. Set Up Your Farm

### Configure cage grid

Edit the two variables in `seed.sql`:
```sql
rows          TEXT[] := ARRAY['A', 'B', 'C', 'D', 'E'];   -- row letters
cages_per_row INT    := 50;                                 -- cages per row
```

| Example Layout | Config | Total Cages |
|---|---|---|
| 5 rows × 50 cages | `['A','B','C','D','E']` × `50` | 250 |
| 3 rows × 30 cages | `['A','B','C']` × `30` | 90 |
| 10 rows × 20 cages | `['A'..'J']` × `20` | 200 |

**Generated labels:** `1A, 2A, 3A... 50A, 1B, 2B... 50B` etc.

Each cage gets **1 mother rabbit** automatically seeded.

### Set your Telegram ID

Replace in `seed.sql`:
```sql
telegram_id = 'your_telegram_id'   -- get from @userinfobot on Telegram
```

---

## 2. Mate a Rabbit

**You say on Telegram:**
```
mating 1C today
```
```
جوزت ١C النهاردة
```

**System does:**
- Creates `breeding_session` with `status = 'pregnant'`
- Calculates `expected_delivery = today + 31 days`
- Guards: rejects if 1C already has an active pregnancy

**Bot replies:**
```
✅ Mating logged for 1C (Cage 1C).
📅 Expected delivery: May 25, 2026 (31 days) 🐇
```

---

## 3. Pregnancy Period

**Duration:** 31 days (auto-calculated)

### Alerts you'll receive:

| Day | Alert |
|---|---|
| Day 24 (7 days before) | 📲 `⚠️ Mother 1C in Cage 1C is due on May 25. Prepare kindling box! 🐇` |
| Day 25-30 | Daily reminder continues |
| Day 31 | Expected delivery day |

> These alerts are sent automatically by `pg_cron` — even when your phone/Mac is off.

---

## 4. Birth Day

**You say on Telegram:**
```
1C gave birth to 7 today
```
```
١C ولدت ٧ النهاردة
```

**With dead count:**
```
1C gave birth 5 alive 2 dead today
```
```
١C ولدت ٥ أحياء و ٢ ميتين
```

**System does:**
- Updates `breeding_session` → `status = 'delivered'` + `actual_delivery = today`
- Creates `litter` → `born_alive = 7`, `born_dead = 0`, `status = 'nursing'`
- Calculates `expected_weaning = today + 30 days`
- All in **one atomic transaction** (no partial failures)

**Bot replies:**
```
✅ Birth: 1C → 7 alive 🍼
📅 Weaning: Jun 24, 2026 (30 days)
```

---

## 5. Nursing Period

**Duration:** 30 days (auto-calculated from birth)

### Alerts you'll receive:

| Day | Alert |
|---|---|
| Day 27 (3 days before weaning) | 📲 `🍼 Litter from Mother 1C in Cage 1C is ready for weaning on Jun 24. 7 kits alive.` |
| Day 28-29 | Daily reminder continues |
| Day 30 | Expected weaning day |

---

## 6. Weaning & Separating Offspring

**You say on Telegram:**
```
got 7 kids from 1C today
```
```
فطمت ٧ من ١C النهاردة
```

**System does (all atomic):**
1. Updates `litter` → `status = 'weaned'` + `weaned_count = 7` + `weaning_date = today`
2. Creates **7 new rabbits** in the database with **unique tags**:
   - `1C-L1-K1`, `1C-L1-K2`, `1C-L1-K3`... `1C-L1-K7`
   - Pattern: `{mother}-L{litter#}-K{kit#}`
3. All offspring have `status = 'growing'` (ready to assign to cages)
4. Creates a re-mating reminder notification

**Bot replies:**
```
✅ 7 kits weaned from 1C. Mother ready for re-mating! 🔁
```

### Second litter from same mother:
Later when you wean 1C's 2nd litter, offspring will be tagged:
- `1C-L2-K1`, `1C-L2-K2`, `1C-L2-K3`...

No tag collisions, ever.

---

## 7. Re-Mating After Weaning

### Immediate reminder (Day 0)
On weaning day, you receive:
```
📲 🔁 Mother 1C (Cage 1C) can be re-mated. 7 kits weaned.
```

### Overdue alert (Day 7+)
If the mother has **NOT been re-mated within 7 days** after weaning, the system sends a **daily overdue alert** until she's mated:

| Days After Weaning | Alert |
|---|---|
| Day 7 | 📲 `🚨 Mother 1C (Cage 1C) has NOT been re-mated! Weaned 7 days ago. Please re-mate ASAP.` |
| Day 8 | 📲 Same alert (8 days ago) |
| Day 9 | 📲 Same alert (9 days ago) |
| ... | Continues daily until you mate her |

**To stop the alerts**, just mate her:
```
mating 1C today
```

The system sees the new pregnancy and stops the overdue alerts.

---

## 8. Financial Logging

Alongside breeding, log all your transactions:

| You Send | Result |
|---|---|
| `buy 500 KG food for 10000` | 📉 Expense: feed, 10000 EGP (20/KG) |
| `اشتريت ٢٠ شيكارة علف بـ ٨٠٠٠` | 📉 Expense: feed, 8000 EGP (400/bag) |
| `sold 50 kg 110 per kilo 30 rabbit` | 📈 Income: sales, 5500 EGP |
| `بعت ٥٠ كيلو بـ ١١٥ الكيلو` | 📈 Income: sales, 5750 EGP |
| `buy medicine for 2000` | 📉 Expense: medicine, 2000 EGP |
| `cleaned the farm` | ❓ "How much did you pay?" |

### Daily summary (8 PM)
```
📲 📊 Daily Summary for Main Farm:
   • 5 transactions today
   • Income: +16,750 EGP
   • Expense: -13,000 EGP
   • Net: +3,750 EGP
```

---

## 9. Notification Timeline

Complete timeline for **one breeding cycle** of mother 1C:

```
Day 0    → You: "mating 1C today"
           ✅ Pregnancy starts. Expected delivery: Day 31

Day 24   → 📲 ⚠️ 1C is due on Day 31. Prepare kindling box!
Day 25-30→ 📲 Daily kindling reminders

Day 31   → You: "1C gave birth 7 today"
           ✅ Litter created. Expected weaning: Day 61

Day 58   → 📲 🍼 1C litter ready for weaning on Day 61. 7 kits.
Day 59-60→ 📲 Daily weaning reminders

Day 61   → You: "got 7 kids from 1C"
           ✅ 7 offspring created (1C-L1-K1 through K7)
           📲 🔁 1C ready for re-mating!

Day 68   → 📲 🚨 1C NOT re-mated! 7 days overdue!
Day 69   → 📲 🚨 1C NOT re-mated! 8 days overdue!
...

Day 70   → You: "mating 1C today"
           ✅ New cycle starts. Overdue alerts stop.
           Expected delivery: Day 101

... cycle repeats ...
```

### All 6 Notification Types

| # | Type | When | Auto-stops |
|---|---|---|---|
| 1 | ⚠️ Kindling Alert | 7 days before delivery | On birth day |
| 2 | 🍼 Weaning Alert | 3 days before weaning | On weaning day |
| 3 | 🔁 Re-mating Reminder | On weaning day | One-time |
| 4 | 🚨 Re-mating Overdue | Daily, 7+ days after weaning | On new mating |
| 5 | 💳 Subscription Warning | 7 days before expiry | On renewal |
| 6 | 📊 Daily Summary | 8 PM daily | Never (daily) |
