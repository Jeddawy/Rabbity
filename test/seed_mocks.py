#!/usr/bin/env python3
import sqlite3
import os
import random
from datetime import date, timedelta
from uuid import uuid4

DB_PATH = os.path.join(os.path.dirname(__file__), "rabbitry_test.db")
FARM_ID = "b0000000-0000-0000-0000-000000000001"

def reset_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    # The setup logic is in bot_simulator, but we can just import it or copy it.
    from bot_simulator import setup_database
    conn = setup_database()
    return conn

def seed_mocks():
    print("🌱 Generating realistic mock data for dashboard...")
    conn = reset_db()
    cur = conn.cursor()
    
    # Get mothers
    cur.execute("SELECT r_id, tag_id, r_c_id FROM rabbit WHERE tag_id != '1A' ORDER BY RANDOM() LIMIT 20")
    mothers = cur.fetchall()

    today = date.today()

    # 1. Active Pregnancies (due soon, due later)
    print("  🤰 Creating 5 pregnancies...")
    for i in range(5):
        m = mothers[i]
        mating_date = today - timedelta(days=random.randint(5, 30))
        expected = mating_date + timedelta(days=31)
        bs_id = str(uuid4())
        cur.execute("INSERT INTO breeding_session (bs_id, bs_f_id, bs_mother_r_id, mating_date, expected_delivery, status) VALUES (?,?,?,?,?,'pregnant')",
                    (bs_id, FARM_ID, m["r_id"], str(mating_date), str(expected)))

    # 2. Nursing Litters (wean soon, wean later)
    print("  🍼 Creating 5 nursing litters...")
    for i in range(5, 10):
        m = mothers[i]
        mating_date = today - timedelta(days=31 + random.randint(5, 25))
        delivery = mating_date + timedelta(days=31)
        expected_weaning = delivery + timedelta(days=30)
        
        bs_id = str(uuid4())
        cur.execute("INSERT INTO breeding_session (bs_id, bs_f_id, bs_mother_r_id, mating_date, expected_delivery, actual_delivery, status) VALUES (?,?,?,?,?,?,'delivered')",
                    (bs_id, FARM_ID, m["r_id"], str(mating_date), str(delivery), str(delivery)))
        
        l_id = str(uuid4())
        born_alive = random.randint(5, 10)
        cur.execute("INSERT INTO litter (l_id, l_f_id, l_bs_id, born_alive, expected_weaning, status) VALUES (?,?,?,?,?,'nursing')",
                    (l_id, FARM_ID, bs_id, born_alive, str(expected_weaning)))

    # 3. Overdue Re-Matings (weaned > 7 days ago, NOT re-mated)
    print("  🚨 Creating 5 overdue re-matings...")
    for i in range(10, 15):
        m = mothers[i]
        weaning_date = today - timedelta(days=random.randint(8, 20))
        delivery = weaning_date - timedelta(days=30)
        mating_date = delivery - timedelta(days=31)
        
        bs_id = str(uuid4())
        cur.execute("INSERT INTO breeding_session (bs_id, bs_f_id, bs_mother_r_id, mating_date, expected_delivery, actual_delivery, status) VALUES (?,?,?,?,?,?,'delivered')",
                    (bs_id, FARM_ID, m["r_id"], str(mating_date), str(delivery), str(delivery)))
        
        l_id = str(uuid4())
        born_alive = random.randint(5, 10)
        cur.execute("INSERT INTO litter (l_id, l_f_id, l_bs_id, born_alive, expected_weaning, weaning_date, weaned_count, status) VALUES (?,?,?,?,?,?,?,'weaned')",
                    (l_id, FARM_ID, bs_id, born_alive, str(weaning_date), str(weaning_date), born_alive))
        
        # Add overdue notification
        cur.execute("INSERT INTO notification (n_id, n_f_id, n_u_id, type, message, scheduled_at, is_sent) VALUES (?,?,?,?,?,?,0)",
                    (str(uuid4()), FARM_ID, "a0000000-0000-0000-0000-000000000001", "remating_overdue", 
                     f"🚨 Mother {m['tag_id']} NOT re-mated! Weaned {(today - weaning_date).days} days ago.", str(today)))

    # 4. Financials (Income vs Expense)
    print("  💰 Creating financial ledger logs...")
    for _ in range(30):
        is_income = random.choice([True, False])
        if is_income:
            cat = "sales"
            price = random.randint(1000, 15000)
            desc = f"Sold {random.randint(10, 50)} rabbits for meat"
            qty = random.randint(20, 100)
        else:
            cat = random.choice(["feed", "medicine", "labor", "utility"])
            price = random.randint(500, 5000)
            desc = f"Bought {cat}"
            qty = random.randint(10, 50) if cat == "feed" else None
            
        days_ago = random.randint(0, 30)
        log_date = today - timedelta(days=days_ago)
        
        cur.execute("INSERT INTO farm_ledger (fl_id, fl_f_id, type, category, fl_total_price, fl_quantity, description, created_at) VALUES (?,?,?,?,?,?,?,?)",
                    (str(uuid4()), FARM_ID, "income" if is_income else "expense", cat, price, qty, desc, f"{log_date} 12:00:00"))

    conn.commit()
    conn.close()
    print("✅ Mock data generated successfully!")

if __name__ == "__main__":
    seed_mocks()
