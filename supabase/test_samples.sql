-- ============================================================
-- Rabbitry SaaS — Test Samples
-- Arabic + English inputs with expected DB results
-- Run AFTER schema.sql + seed.sql + helpers.sql
-- ============================================================

-- ============================================================
-- SECTION 1: FINANCIAL TRANSACTIONS
-- ============================================================

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 1: English — Feed purchase with quantity            │
-- │ Input: "buy 1000 KG food for 20000 EGP"                 │
-- │ Expected: expense, feed, 20000, unit_price=20 (derived)  │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'expense', 'feed',
    20000,       -- fl_total_price
    20,          -- fl_unit_price (derived: 20000/1000)
    1000,        -- fl_quantity
    'KG',        -- fl_quantity_unit
    NULL,        -- fl_item_count
    'Bought 1000 KG feed for 20000 EGP',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 2: Arabic — Feed purchase                           │
-- │ Input: "اشتريت ١٠٠٠ كيلو علف بـ ٢٠٠٠٠ جنيه"            │
-- │ Expected: expense, feed, 20000, unit_price=20             │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'expense', 'feed',
    20000, 20, 1000, 'KG', NULL,
    'شراء ١٠٠٠ كيلو علف بـ ٢٠٠٠٠ جنيه',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 3: English — Sale with unit price + item count      │
-- │ Input: "Sold 100 Kg, 110 EGP/kilo, 60 rabbit"           │
-- │ Expected: income, sales, 11000 (derived), 110, 100, 60   │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'income', 'sales',
    11000,       -- fl_total_price (derived: 110 × 100)
    110,         -- fl_unit_price
    100,         -- fl_quantity
    'KG',        -- fl_quantity_unit
    60,          -- fl_item_count (60 rabbits)
    'Sold 100 KG (60 rabbits) at 110 EGP/kg',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 4: Arabic — Sale with unit price + item count       │
-- │ Input: "بعت ١٠٠ كيلو بـ ١١٠ جنيه للكيلو ٦٠ أرنب"       │
-- │ Expected: income, sales, 11000, 110, 100 KG, 60          │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'income', 'sales',
    11000, 110, 100, 'KG', 60,
    'بيع ١٠٠ كيلو (٦٠ أرنب) بسعر ١١٠ جنيه/كيلو',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 5: English — Medicine (price only, no quantity)      │
-- │ Input: "buy medicine for 2000 EGP"                       │
-- │ Expected: expense, medicine, 2000, rest NULL              │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'expense', 'medicine',
    2000, NULL, NULL, NULL, NULL,
    'Bought medicine for 2000 EGP',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 6: Arabic — Medicine                                │
-- │ Input: "شريت دوا بـ ٢٠٠٠ جنيه"                          │
-- │ Expected: expense, medicine, 2000                         │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'expense', 'medicine',
    2000, NULL, NULL, NULL, NULL,
    'شراء أدوية بـ ٢٠٠٠ جنيه',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 7: English — Utility (labor)                        │
-- │ Input: "paid 500 for farm cleaning"                      │
-- │ Expected: expense, utility, 500                           │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'expense', 'utility',
    500, NULL, NULL, NULL, NULL,
    'Farm cleaning service',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 8: Arabic — Utility                                 │
-- │ Input: "دفعت ٥٠٠ جنيه تنظيف المزرعة"                    │
-- │ Expected: expense, utility, 500                           │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'expense', 'utility',
    500, NULL, NULL, NULL, NULL,
    'تنظيف المزرعة ٥٠٠ جنيه',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 9: Arabic — Feed in bags                            │
-- │ Input: "اشتريت ٢٠ شيكارة علف بـ ٨٠٠٠ جنيه"             │
-- │ Expected: expense, feed, 8000, unit=400 (derived), bags   │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'expense', 'feed',
    8000, 400, 20, 'bags', NULL,
    'شراء ٢٠ شيكارة علف بـ ٨٠٠٠ جنيه',
    'a0000000-0000-0000-0000-000000000001'
);

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 10: Arabic — Mixed sale with colloquial Egyptian     │
-- │ Input: "باعت النهاردة ٥٠ كيلو بـ ١١٥ الكيلو"            │
-- │ Expected: income, sales, 5750 (derived), 115, 50 KG       │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO farm_ledger (fl_f_id, type, category, fl_total_price, fl_unit_price, fl_quantity, fl_quantity_unit, fl_item_count, description, logged_by)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'income', 'sales',
    5750, 115, 50, 'KG', NULL,
    'بيع ٥٠ كيلو النهاردة بـ ١١٥ جنيه/كيلو',
    'a0000000-0000-0000-0000-000000000001'
);


-- ============================================================
-- SECTION 2: BREEDING LIFECYCLE
-- ============================================================

-- Using rabbit "1A" (first mother from seed data)

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 11: English — Mating                                │
-- │ Input: "mating rabbit 1A today"                          │
-- │ Expected: breeding_session with expected_delivery +31d    │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO breeding_session (bs_f_id, bs_mother_r_id, mating_date, expected_delivery, status)
SELECT
    'b0000000-0000-0000-0000-000000000001',
    r.r_id,
    CURRENT_DATE,
    CURRENT_DATE + INTERVAL '31 days',
    'pregnant'
FROM rabbit r
WHERE r.tag_id = '1A'
  AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001';

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 12: Arabic — Mating                                 │
-- │ Input: "جوزت أرنبة ٢A النهاردة"                          │
-- │ Expected: breeding_session for rabbit 2A                  │
-- └──────────────────────────────────────────────────────────┘

INSERT INTO breeding_session (bs_f_id, bs_mother_r_id, mating_date, expected_delivery, status)
SELECT
    'b0000000-0000-0000-0000-000000000001',
    r.r_id,
    CURRENT_DATE,
    CURRENT_DATE + INTERVAL '31 days',
    'pregnant'
FROM rabbit r
WHERE r.tag_id = '2A'
  AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001';

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 13: English — Birth                                  │
-- │ Input: "1A gave birth to 8 rabbits today"                 │
-- │ Expected: update session → delivered, create litter       │
-- └──────────────────────────────────────────────────────────┘

-- First, update the breeding session
UPDATE breeding_session
SET actual_delivery = CURRENT_DATE, status = 'delivered'
WHERE bs_mother_r_id = (
    SELECT r_id FROM rabbit WHERE tag_id = '1A' AND r_f_id = 'b0000000-0000-0000-0000-000000000001'
)
AND status = 'pregnant';

-- Then, create the litter
INSERT INTO litter (l_f_id, l_bs_id, born_alive, born_dead, expected_weaning, status)
SELECT
    'b0000000-0000-0000-0000-000000000001',
    bs.bs_id,
    8,                                          -- born_alive
    0,                                          -- born_dead
    CURRENT_DATE + INTERVAL '30 days',          -- expected_weaning
    'nursing'
FROM breeding_session bs
JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
WHERE r.tag_id = '1A'
  AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001'
  AND bs.status = 'delivered'
ORDER BY bs.mating_date DESC
LIMIT 1;

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 14: Arabic — Birth with dead count                   │
-- │ Input: "٢A ولدت ٦ أحياء و ٢ ميتين النهاردة"              │
-- │ Expected: litter with born_alive=6, born_dead=2           │
-- └──────────────────────────────────────────────────────────┘

UPDATE breeding_session
SET actual_delivery = CURRENT_DATE, status = 'delivered'
WHERE bs_mother_r_id = (
    SELECT r_id FROM rabbit WHERE tag_id = '2A' AND r_f_id = 'b0000000-0000-0000-0000-000000000001'
)
AND status = 'pregnant';

INSERT INTO litter (l_f_id, l_bs_id, born_alive, born_dead, expected_weaning, status)
SELECT
    'b0000000-0000-0000-0000-000000000001',
    bs.bs_id,
    6,                                          -- born_alive
    2,                                          -- born_dead
    CURRENT_DATE + INTERVAL '30 days',
    'nursing'
FROM breeding_session bs
JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
WHERE r.tag_id = '2A'
  AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001'
  AND bs.status = 'delivered'
ORDER BY bs.mating_date DESC
LIMIT 1;

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 15: English — Weaning                                │
-- │ Input: "got 8 kids from 1A today"                         │
-- │ Expected: litter → weaned, 8 offspring rabbits created    │
-- └──────────────────────────────────────────────────────────┘

-- Update litter to weaned
UPDATE litter
SET weaned_count = 8,
    weaning_date = CURRENT_DATE,
    status = 'weaned'
WHERE l_bs_id = (
    SELECT bs.bs_id
    FROM breeding_session bs
    JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
    WHERE r.tag_id = '1A'
      AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001'
    ORDER BY bs.mating_date DESC
    LIMIT 1
);

-- Create 8 offspring
INSERT INTO rabbit (r_f_id, r_parent_l_id, tag_id, gender, status)
SELECT
    'b0000000-0000-0000-0000-000000000001',
    l.l_id,
    '1A-kit-' || gs,
    'female',
    'growing'
FROM litter l
JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
CROSS JOIN generate_series(1, 8) AS gs
WHERE r.tag_id = '1A'
  AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001'
  AND l.status = 'weaned';

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 16: Arabic — Weaning                                 │
-- │ Input: "فطمت ٦ من ٢A النهاردة"                            │
-- │ Expected: litter → weaned, 6 offspring created            │
-- └──────────────────────────────────────────────────────────┘

UPDATE litter
SET weaned_count = 6,
    weaning_date = CURRENT_DATE,
    status = 'weaned'
WHERE l_bs_id = (
    SELECT bs.bs_id
    FROM breeding_session bs
    JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
    WHERE r.tag_id = '2A'
      AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001'
    ORDER BY bs.mating_date DESC
    LIMIT 1
);

INSERT INTO rabbit (r_f_id, r_parent_l_id, tag_id, gender, status)
SELECT
    'b0000000-0000-0000-0000-000000000001',
    l.l_id,
    '2A-kit-' || gs,
    'female',
    'growing'
FROM litter l
JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
CROSS JOIN generate_series(1, 6) AS gs
WHERE r.tag_id = '2A'
  AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001'
  AND l.status = 'weaned';


-- ============================================================
-- SECTION 3: NOTIFICATION TESTS
-- ============================================================

-- ┌──────────────────────────────────────────────────────────┐
-- │ TEST 17: Manually trigger kindling alert check            │
-- │ To test: set a breeding session expected_delivery to      │
-- │ within 7 days, then run the alert function                │
-- └──────────────────────────────────────────────────────────┘

-- Create a session that's due in 3 days (should trigger kindling alert)
INSERT INTO breeding_session (bs_f_id, bs_mother_r_id, mating_date, expected_delivery, status)
SELECT
    'b0000000-0000-0000-0000-000000000001',
    r.r_id,
    CURRENT_DATE - INTERVAL '28 days',
    CURRENT_DATE + INTERVAL '3 days',
    'pregnant'
FROM rabbit r
WHERE r.tag_id = '3A'
  AND r.r_f_id = 'b0000000-0000-0000-0000-000000000001';

-- Run the alert generator
SELECT fn_generate_kindling_alerts();

-- Verify: should have 1 kindling alert
-- SELECT * FROM notification WHERE type = 'kindling_alert';


-- ============================================================
-- SECTION 4: VERIFICATION QUERIES
-- ============================================================

-- Financial summary
-- SELECT type, category, COUNT(*), SUM(fl_total_price) AS total
-- FROM farm_ledger
-- WHERE fl_f_id = 'b0000000-0000-0000-0000-000000000001'
-- GROUP BY type, category
-- ORDER BY type, category;

-- Expected:
--  type    | category | count | total
-- ---------+----------+-------+--------
--  expense | feed     |   3   | 48000
--  expense | medicine |   2   |  4000
--  expense | utility  |   2   |  1000
--  income  | sales    |   2   | 16750

-- Breeding sessions
-- SELECT r.tag_id, bs.status, bs.mating_date, bs.expected_delivery, bs.actual_delivery
-- FROM breeding_session bs
-- JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
-- ORDER BY bs.mating_date;

-- Litters
-- SELECT r.tag_id, l.born_alive, l.born_dead, l.weaned_count, l.status, l.expected_weaning
-- FROM litter l
-- JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
-- JOIN rabbit r ON r.r_id = bs.bs_mother_r_id
-- ORDER BY l.created_at;

-- Offspring count
-- SELECT COUNT(*) AS offspring FROM rabbit WHERE status = 'growing';
-- Expected: 14 (8 from 1A + 6 from 2A)

-- Active pregnancies (should show 3A)
-- SELECT * FROM v_active_pregnancies;

-- Notifications
-- SELECT type, message, is_sent, scheduled_at FROM notification ORDER BY created_at;

-- Monthly P&L
-- SELECT * FROM v_monthly_pnl;
