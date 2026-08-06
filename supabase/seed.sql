-- ============================================================
-- Rabbitry SaaS — Seed Data v1.1
-- Run AFTER schema.sql
-- ============================================================
-- Seeds:
--   • 1 User (your account)
--   • 1 Farm
--   • 1 Subscription (active, basic tier)
--   • Dynamic cage grid (configurable rows × cages per row)
--   • 1 Mother Rabbit per cage
-- ============================================================

-- ============================================================
-- ⚙️  CONFIGURATION — Change these values to match YOUR farm
-- ============================================================
-- rows:           Array of row letters     → {'A','B','C','D','E'}
-- cages_per_row:  Number of cages per row  → 50
--
-- Result: 1A..50A, 1B..50B, 1C..50C, 1D..50D, 1E..50E = 250 cages
-- ============================================================

-- 1. Create your user account
-- ⚠️  REPLACE 'your_telegram_id' with your actual Telegram ID
INSERT INTO "user" (u_id, email, telegram_id, full_name, role)
VALUES (
    'a0000000-0000-0000-0000-000000000001',
    'admin@rabbitry.app',
    'your_telegram_id',       -- REPLACE THIS
    'Farm Owner',
    'admin'
);

-- 2. Create the farm
INSERT INTO farm (f_id, f_u_id, name, location)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'a0000000-0000-0000-0000-000000000001',
    'Main Farm',
    'Egypt'
);

-- 3. Create active subscription
INSERT INTO subscription (s_f_id, tier, is_system_locked, expires_at)
VALUES (
    'b0000000-0000-0000-0000-000000000001',
    'basic',
    false,
    now() + INTERVAL '1 year'
);

-- 4. Create dynamic cage grid + mother rabbits
DO $$
DECLARE
    -- ⚙️ EDIT THESE TWO LINES TO CONFIGURE YOUR FARM LAYOUT
    rows          TEXT[] := ARRAY['A', 'B', 'C', 'D', 'E'];   -- row letters
    cages_per_row INT    := 50;                                 -- cages per row

    row_letter    TEXT;
    cage_num      INT;
    cage_label    TEXT;
    new_cage_id   UUID;
    farm_id       UUID := 'b0000000-0000-0000-0000-000000000001';
BEGIN
    FOREACH row_letter IN ARRAY rows LOOP
        FOR cage_num IN 1..cages_per_row LOOP
            cage_label := cage_num || row_letter;  -- e.g. "1A", "23B", "50E"

            -- Insert cage
            INSERT INTO cage (c_id, c_f_id, label, zone)
            VALUES (
                gen_random_uuid(),
                farm_id,
                cage_label,
                'production'::cage_zone
            )
            RETURNING c_id INTO new_cage_id;

            -- Insert mother rabbit in this cage
            INSERT INTO rabbit (r_f_id, r_c_id, tag_id, gender, status)
            VALUES (
                farm_id,
                new_cage_id,
                cage_label,                         -- tag matches cage label
                'female'::rabbit_gender,
                'active'::rabbit_status
            );
        END LOOP;
    END LOOP;

    RAISE NOTICE '✅ Created % cages and % mother rabbits across % rows',
        array_length(rows, 1) * cages_per_row,
        array_length(rows, 1) * cages_per_row,
        array_length(rows, 1);
END $$;

-- ============================================================
-- VERIFICATION QUERIES (run these to confirm)
-- ============================================================
-- SELECT COUNT(*) FROM cage;                        -- expect: 250 (5 rows × 50)
-- SELECT COUNT(*) FROM rabbit;                     -- expect: 250
-- SELECT label FROM cage ORDER BY label LIMIT 10;  -- expect: 10A, 10B, 10C...
-- SELECT * FROM subscription;                      -- expect: 1 active
-- SELECT * FROM "user";                            -- expect: 1 admin
