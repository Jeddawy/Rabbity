#!/usr/bin/env python3
"""
Rabbitry Bot Simulator — Zero-Setup Local Testing
Uses SQLite (built into Python) — no Docker or PostgreSQL needed.
Simulates the Telegram bot flow in your terminal.

Usage:
  # Without AI (mock parser):
  python3 test/bot_simulator.py

  # With real Gemini AI (free API key):
  export GEMINI_API_KEY=your_key_here
  python3 test/bot_simulator.py
"""

import os
import sys
import json
import re
import sqlite3
import urllib.request
from datetime import date, timedelta
from uuid import uuid4

# ============================================================
# CONFIG
# ============================================================
DB_PATH = os.path.join(os.path.dirname(__file__), "rabbitry_test.db")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash-lite"

FARM_ID = "b0000000-0000-0000-0000-000000000001"
USER_ID = "a0000000-0000-0000-0000-000000000001"
GESTATION_DAYS = 31
WEANING_DAYS = 30

# ============================================================
# GEMINI SYSTEM PROMPT
# ============================================================
SYSTEM_PROMPT = """You are a rabbit farm management assistant. Parse messages in Arabic or English.

## MESSAGE TYPES:

### Type 1: Financial Transactions
Extract: type (income/expense), category (feed/medicine/sales/utility/labor/equipment/other),
fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit (KG/units/bags/liters), fl_item_count, description.
Rules:
- If total_price + quantity given but not unit_price → DERIVE: unit_price = total_price / quantity
- If unit_price + quantity given but not total_price → DERIVE: total_price = unit_price * quantity
- If only total_price given → set quantity fields to null
- If total_price MISSING → return error
- buy/bought/purchased/اشتريت/شريت → expense. sold/sale/بعت/باعت → income
- food/feed/علف/شيكارة → feed. medicine/دواء/دوا → medicine. sold/بيع → sales

### Type 2: Breeding Events
Detect: mating/mated/جوزت, birth/gave birth/ولدت, weaning/got kids/فطمت
Extract: event_type (mating|birth|weaning), tag_id, count, dead_count, date (YYYY-MM-DD)

### Output (JSON only, no markdown):
Financial: { "message_type": "financial", "type": "...", "category": "...", "fl_total_price": ..., "fl_unit_price": ..., "fl_quantity": ..., "fl_quantity_unit": "...", "fl_item_count": ..., "description": "..." }
Breeding: { "message_type": "breeding", "event_type": "...", "tag_id": "...", "count": ..., "dead_count": ..., "date": "YYYY-MM-DD" }
Error: { "message_type": "error", "error": "missing_price", "follow_up": "How much did you pay?" }
Unknown: { "message_type": "unknown", "follow_up": "..." }"""


# ============================================================
# DATABASE SETUP (SQLite)
# ============================================================
def setup_database():
    """Create SQLite schema mirroring PostgreSQL structure."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS farm (
            f_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            location TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS cage (
            c_id TEXT PRIMARY KEY,
            c_f_id TEXT NOT NULL REFERENCES farm(f_id),
            label TEXT NOT NULL,
            zone TEXT DEFAULT 'production',
            UNIQUE(c_f_id, label)
        );

        CREATE TABLE IF NOT EXISTS rabbit (
            r_id TEXT PRIMARY KEY,
            r_f_id TEXT NOT NULL REFERENCES farm(f_id),
            r_c_id TEXT REFERENCES cage(c_id),
            r_parent_l_id TEXT,
            tag_id TEXT NOT NULL,
            gender TEXT DEFAULT 'female',
            status TEXT DEFAULT 'active',
            is_operational_locked INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(r_f_id, tag_id)
        );

        CREATE TABLE IF NOT EXISTS breeding_session (
            bs_id TEXT PRIMARY KEY,
            bs_f_id TEXT NOT NULL REFERENCES farm(f_id),
            bs_mother_r_id TEXT NOT NULL REFERENCES rabbit(r_id),
            mating_date DATE NOT NULL,
            expected_delivery DATE NOT NULL,
            actual_delivery DATE,
            status TEXT DEFAULT 'pregnant',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS litter (
            l_id TEXT PRIMARY KEY,
            l_f_id TEXT NOT NULL REFERENCES farm(f_id),
            l_bs_id TEXT NOT NULL UNIQUE REFERENCES breeding_session(bs_id),
            born_alive INTEGER DEFAULT 0,
            born_dead INTEGER DEFAULT 0,
            weaned_count INTEGER,
            expected_weaning DATE,
            weaning_date DATE,
            status TEXT DEFAULT 'nursing',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS farm_ledger (
            fl_id TEXT PRIMARY KEY,
            fl_f_id TEXT NOT NULL REFERENCES farm(f_id),
            fl_l_id TEXT REFERENCES litter(l_id),
            type TEXT NOT NULL,
            category TEXT NOT NULL,
            fl_total_price REAL NOT NULL,
            fl_unit_price REAL,
            fl_quantity REAL,
            fl_quantity_unit TEXT,
            fl_item_count INTEGER,
            description TEXT,
            logged_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS notification (
            n_id TEXT PRIMARY KEY,
            n_f_id TEXT NOT NULL REFERENCES farm(f_id),
            n_u_id TEXT NOT NULL,
            type TEXT NOT NULL,
            ref_id TEXT,
            message TEXT NOT NULL,
            is_sent INTEGER DEFAULT 0,
            scheduled_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Seed if empty
    cur.execute("SELECT COUNT(*) FROM farm")
    if cur.fetchone()[0] == 0:
        print("   🌱 Seeding database...")
        cur.execute("INSERT INTO farm VALUES (?, 'Main Farm', 'Egypt', CURRENT_TIMESTAMP)", (FARM_ID,))

        # Create cage grid: 5 rows (A-E) × 10 cages each = 50 (small for testing)
        rows = ['A', 'B', 'C', 'D', 'E']
        cages_per_row = 10
        for row_letter in rows:
            for n in range(1, cages_per_row + 1):
                label = f"{n}{row_letter}"
                c_id = str(uuid4())
                cur.execute("INSERT INTO cage VALUES (?, ?, ?, 'production')", (c_id, FARM_ID, label))
                r_id = str(uuid4())
                cur.execute("INSERT INTO rabbit (r_id, r_f_id, r_c_id, tag_id, gender, status) VALUES (?, ?, ?, ?, 'female', 'active')",
                           (r_id, FARM_ID, c_id, label))

        print(f"   ✅ Seeded: {len(rows) * cages_per_row} cages + {len(rows) * cages_per_row} mothers")

    conn.commit()
    return conn


# ============================================================
# AI PARSING
# ============================================================
def call_gemini(message: str) -> dict:
    """Call Gemini API."""
    if not GEMINI_API_KEY:
        return mock_parse(message)

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": SYSTEM_PROMPT + "\n\nParse this message:\n" + message}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1024}
    }

    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            clean = text.replace("```json", "").replace("```", "").strip()
            return json.loads(clean)
    except Exception as e:
        print(f"   ❌ Gemini error: {e}")
        return {"message_type": "error", "follow_up": "AI parsing failed."}


def mock_parse(message: str) -> dict:
    """Fallback parser without API."""
    msg = message.lower()
    ar_nums = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
    msg_normalized = msg.translate(ar_nums)

    # Extract tag (e.g. 1A, 2B, 10C)
    def find_tag(s):
        m = re.search(r'(\d+[A-Za-z])', s)
        return m.group(1).upper() if m else None

    # Extract numbers
    def find_numbers(s):
        return [int(x) for x in re.findall(r'\d+', s.translate(ar_nums))]

    tag = find_tag(message) or find_tag(msg_normalized)
    nums = find_numbers(message)

    # Breeding
    if any(w in msg for w in ['mating', 'mated', 'جوزت', 'تجويز']):
        return {"message_type": "breeding", "event_type": "mating", "tag_id": tag or "1A", "count": None, "dead_count": 0, "date": str(date.today())}
    if any(w in msg for w in ['birth', 'gave birth', 'ولدت', 'ولاده']):
        count = nums[0] if nums else 0
        dead = nums[1] if len(nums) > 1 and any(w in msg for w in ['dead', 'ميت', 'ميتين']) else 0
        return {"message_type": "breeding", "event_type": "birth", "tag_id": tag or "1A", "count": count, "dead_count": dead, "date": str(date.today())}
    if any(w in msg for w in ['wean', 'got', 'kids from', 'فطمت', 'فطم']):
        count = nums[0] if nums else 0
        return {"message_type": "breeding", "event_type": "weaning", "tag_id": tag or "1A", "count": count, "dead_count": 0, "date": str(date.today())}

    # Financial
    if any(w in msg for w in ['buy', 'bought', 'اشتريت', 'شريت', 'paid', 'دفعت']):
        price = max(nums) if nums else 0
        qty = min(nums) if len(nums) > 1 else None
        cat = 'feed' if any(w in msg for w in ['food', 'feed', 'علف', 'شيكارة']) else 'medicine' if any(w in msg for w in ['medicine', 'دواء', 'دوا']) else 'utility'
        unit_price = round(price / qty, 2) if qty and qty != price else None
        return {"message_type": "financial", "type": "expense", "category": cat, "fl_total_price": price, "fl_unit_price": unit_price, "fl_quantity": qty, "fl_quantity_unit": "KG" if qty else None, "fl_item_count": None, "description": message}
    if any(w in msg for w in ['sold', 'sale', 'بعت', 'باعت', 'بيع']):
        if len(nums) >= 2:
            return {"message_type": "financial", "type": "income", "category": "sales", "fl_total_price": nums[0] * nums[1] if len(nums) == 2 else nums[0], "fl_unit_price": nums[1] if len(nums) >= 2 else None, "fl_quantity": nums[0], "fl_quantity_unit": "KG", "fl_item_count": nums[2] if len(nums) >= 3 else None, "description": message}
        price = nums[0] if nums else 0
        return {"message_type": "financial", "type": "income", "category": "sales", "fl_total_price": price, "fl_unit_price": None, "fl_quantity": None, "fl_quantity_unit": None, "fl_item_count": None, "description": message}

    # No price detected
    if not nums:
        return {"message_type": "error", "error": "missing_price", "follow_up": "How much did you pay? / دفعت كام؟"}

    return {"message_type": "unknown", "follow_up": "I couldn't understand. Try rephrasing? / معرفتش أفهم، حاول تاني"}


# ============================================================
# HANDLERS
# ============================================================
def handle_financial(parsed, conn):
    cur = conn.cursor()
    p = parsed
    if p.get("fl_total_price") and p.get("fl_quantity") and not p.get("fl_unit_price"):
        p["fl_unit_price"] = round(p["fl_total_price"] / p["fl_quantity"], 2)
    if p.get("fl_unit_price") and p.get("fl_quantity") and not p.get("fl_total_price"):
        p["fl_total_price"] = round(p["fl_unit_price"] * p["fl_quantity"], 2)

    fl_id = str(uuid4())
    cur.execute("""INSERT INTO farm_ledger (fl_id, fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (fl_id, FARM_ID, p["type"], p["category"], p.get("fl_total_price"), p.get("fl_unit_price"), p.get("fl_quantity"), p.get("fl_quantity_unit"), p.get("fl_item_count"), p.get("description"), USER_ID))
    conn.commit()
    emoji = "📈" if p["type"] == "income" else "📉"
    unit = f" ({p['fl_unit_price']}/{p.get('fl_quantity_unit', 'unit')})" if p.get("fl_unit_price") else ""
    return f"{emoji} ✅ {p['type'].upper()} | {p['category']} | {p.get('fl_total_price', '?')} EGP{unit}\n      {p.get('description', '')}"


def handle_breeding(parsed, conn):
    cur = conn.cursor()
    tag = parsed["tag_id"]
    evt_date = parsed.get("date", str(date.today()))

    cur.execute("SELECT r_id, r_c_id FROM rabbit WHERE tag_id = ? AND r_f_id = ?", (tag, FARM_ID))
    rabbit = cur.fetchone()
    if not rabbit:
        return f"❌ Rabbit '{tag}' not found!"
    r_id = rabbit["r_id"]

    cage_label = "N/A"
    if rabbit["r_c_id"]:
        cur.execute("SELECT label FROM cage WHERE c_id = ?", (rabbit["r_c_id"],))
        c = cur.fetchone()
        if c: cage_label = c["label"]

    if parsed["event_type"] == "mating":
        expected = date.fromisoformat(evt_date) + timedelta(days=GESTATION_DAYS)
        bs_id = str(uuid4())
        cur.execute("INSERT INTO breeding_session (bs_id, bs_f_id, bs_mother_r_id, mating_date, expected_delivery, status) VALUES (?,?,?,?,?,'pregnant')",
                    (bs_id, FARM_ID, r_id, evt_date, str(expected)))
        conn.commit()
        return f"✅ Mating: {tag} (Cage {cage_label})\n      📅 Expected delivery: {expected} ({GESTATION_DAYS} days) 🐇"

    if parsed["event_type"] == "birth":
        cur.execute("SELECT bs_id FROM breeding_session WHERE bs_mother_r_id = ? AND status IN ('mated','pregnant') ORDER BY mating_date DESC LIMIT 1", (r_id,))
        bs = cur.fetchone()
        if not bs:
            return f"❌ No pregnancy for {tag}. Log mating first!"
        alive = parsed.get("count", 0)
        dead = parsed.get("dead_count", 0)
        exp_wean = date.fromisoformat(evt_date) + timedelta(days=WEANING_DAYS)
        cur.execute("UPDATE breeding_session SET actual_delivery = ?, status = 'delivered' WHERE bs_id = ?", (evt_date, bs["bs_id"]))
        l_id = str(uuid4())
        cur.execute("INSERT INTO litter (l_id, l_f_id, l_bs_id, born_alive, born_dead, expected_weaning, status) VALUES (?,?,?,?,?,?,'nursing')",
                    (l_id, FARM_ID, bs["bs_id"], alive, dead, str(exp_wean)))
        conn.commit()
        dead_str = f", {dead} dead 💀" if dead > 0 else ""
        return f"✅ Birth: {tag} → {alive} alive 🍼{dead_str}\n      📅 Weaning: {exp_wean} ({WEANING_DAYS} days)"

    if parsed["event_type"] == "weaning":
        cur.execute("""SELECT l.l_id, l.born_alive FROM litter l
                       JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
                       WHERE bs.bs_mother_r_id = ? AND l.status = 'nursing'
                       ORDER BY l.created_at DESC LIMIT 1""", (r_id,))
        litter = cur.fetchone()
        if not litter:
            return f"❌ No nursing litter for {tag}."
        count = parsed.get("count") or litter["born_alive"]
        cur.execute("UPDATE litter SET weaned_count = ?, weaning_date = ?, status = 'weaned' WHERE l_id = ?", (count, evt_date, litter["l_id"]))
        for i in range(1, count + 1):
            cur.execute("INSERT INTO rabbit (r_id, r_f_id, r_parent_l_id, tag_id, gender, status) VALUES (?,?,?,?,?,?)",
                       (str(uuid4()), FARM_ID, litter["l_id"], f"{tag}-kit-{i}", "female", "growing"))
        conn.commit()
        return f"✅ Weaned {count} kits from {tag}\n      🔁 Mother ready for re-mating!"

    return f"❌ Unknown event: {parsed['event_type']}"


def show_status(conn):
    cur = conn.cursor()
    print("\n" + "═" * 50)
    print("  📊 FARM STATUS")
    print("═" * 50)

    for label, query in [
        ("🐇 Total rabbits", "SELECT COUNT(*) FROM rabbit WHERE r_f_id = ?"),
        ("🐣 Growing kits", "SELECT COUNT(*) FROM rabbit WHERE r_f_id = ? AND status = 'growing'"),
        ("🤰 Pregnancies", "SELECT COUNT(*) FROM breeding_session WHERE bs_f_id = ? AND status IN ('mated','pregnant')"),
        ("🍼 Nursing litters", "SELECT COUNT(*) FROM litter WHERE l_f_id = ? AND status = 'nursing'"),
        ("💰 Ledger entries", "SELECT COUNT(*) FROM farm_ledger WHERE fl_f_id = ?"),
    ]:
        cur.execute(query, (FARM_ID,))
        print(f"  {label}: {cur.fetchone()[0]}")

    cur.execute("SELECT type, SUM(fl_total_price) FROM farm_ledger WHERE fl_f_id = ? GROUP BY type", (FARM_ID,))
    for row in cur.fetchall():
        emoji = "📈" if row[0] == "income" else "📉"
        print(f"  {emoji} Total {row[0]}: {row[1]:,.0f} EGP")

    cur.execute("""SELECT r.tag_id, c.label, bs.expected_delivery,
                   julianday(bs.expected_delivery) - julianday('now') as days_left
                   FROM breeding_session bs
                   JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
                   LEFT JOIN cage c ON c.c_id = r.r_c_id
                   WHERE bs.status IN ('mated','pregnant') AND bs.bs_f_id = ?
                   ORDER BY bs.expected_delivery""", (FARM_ID,))
    pregnancies = cur.fetchall()
    if pregnancies:
        print(f"\n  🐇 Upcoming Births:")
        for p in pregnancies:
            print(f"     {p[0]} (Cage {p[1]}) → {p[2]} ({int(p[3])} days)")

    cur.execute("""SELECT r.tag_id, c.label, l.expected_weaning, l.born_alive
                   FROM litter l
                   JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
                   JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
                   LEFT JOIN cage c ON c.c_id = r.r_c_id
                   WHERE l.status = 'nursing' AND l.l_f_id = ?""", (FARM_ID,))
    litters = cur.fetchall()
    if litters:
        print(f"\n  🍼 Nursing Litters:")
        for l in litters:
            print(f"     {l[0]} (Cage {l[1]}) → {l[3]} kits, wean by {l[2]}")

    print("═" * 50 + "\n")


# ============================================================
# MAIN
# ============================================================
def main():
    print()
    print("  🐇 ═══════════════════════════════════════")
    print("     RABBITRY BOT SIMULATOR")
    print("     ═══════════════════════════════════════")
    print()
    if GEMINI_API_KEY:
        print(f"  🤖 AI:  Gemini {GEMINI_MODEL} (real parsing)")
    else:
        print("  🤖 AI:  Mock parser (set GEMINI_API_KEY for real AI)")
    print(f"  🗄️  DB:  SQLite @ {DB_PATH}")
    print()
    print("  Try these messages:")
    print("    • buy 500 KG food for 10000")
    print("    • اشتريت ١٠٠٠ كيلو علف بـ ٢٠٠٠٠ جنيه")
    print("    • sold 50 kg 110 per kilo 30 rabbit")
    print("    • بعت ١٠٠ كيلو بـ ١١٠ جنيه ٦٠ ارنب")
    print("    • mating 1A today")
    print("    • جوزت ٢A النهاردة")
    print("    • 1A gave birth to 8 today")
    print("    • فطمت ٨ من 1A")
    print()
    print("  Commands:  status | history | quit")
    print()

    conn = setup_database()
    print(f"  ✅ Database ready!\n")

    while True:
        try:
            msg = input("  📱 You > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  👋 Bye!")
            break

        if not msg:
            continue
        if msg.lower() == "quit":
            print("  👋 Bye!")
            break
        if msg.lower() == "status":
            show_status(conn)
            continue
        if msg.lower() == "history":
            cur = conn.cursor()
            cur.execute("SELECT type, category, fl_total_price, description, created_at FROM farm_ledger WHERE fl_f_id = ? ORDER BY created_at DESC LIMIT 10", (FARM_ID,))
            rows = cur.fetchall()
            if rows:
                print("\n  📜 Last 10 transactions:")
                for r in rows:
                    emoji = "📈" if r[0] == "income" else "📉"
                    print(f"     {emoji} {r[0]} | {r[1]} | {r[2]:,.0f} EGP — {r[3]}")
                print()
            else:
                print("  📜 No transactions yet.\n")
            continue

        print("     ⏳ Parsing...")
        parsed = call_gemini(msg)
        print(f"     🧠 AI: {json.dumps(parsed, ensure_ascii=False)}")
        print()

        if parsed.get("message_type") == "financial":
            print(f"  🤖 > {handle_financial(parsed, conn)}")
        elif parsed.get("message_type") == "breeding":
            print(f"  🤖 > {handle_breeding(parsed, conn)}")
        elif parsed.get("message_type") == "error":
            print(f"  🤖 > ❓ {parsed.get('follow_up', 'Need more info')}")
        else:
            print(f"  🤖 > 🤔 {parsed.get('follow_up', 'Could not understand')}")
        print()

    conn.close()


if __name__ == "__main__":
    main()
