-- ============================================================
-- Rabbitry SaaS — Cron & Notification Setup
-- Run AFTER schema.sql and seed.sql
-- ============================================================
-- Sets up pg_cron jobs that run inside Supabase for FREE.
-- These work even when your Mac is off.
-- ============================================================

-- ============================================================
-- 1. FUNCTION: Generate kindling alerts (7 days before birth)
-- ============================================================

CREATE OR REPLACE FUNCTION fn_generate_kindling_alerts()
RETURNS void AS $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN
        SELECT
            bs.bs_id,
            bs.bs_f_id,
            r.tag_id,
            c.label AS cage_label,
            bs.expected_delivery,
            f.f_u_id
        FROM breeding_session bs
        JOIN rabbit r  ON r.r_id  = bs.bs_mother_r_id
        LEFT JOIN cage c ON c.c_id = r.r_c_id
        JOIN farm f    ON f.f_id  = bs.bs_f_id
        WHERE bs.status IN ('mated', 'pregnant')
          AND bs.expected_delivery BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '7 days'
          AND NOT EXISTS (
              SELECT 1 FROM notification n
              WHERE n.ref_id = bs.bs_id
                AND n.type = 'kindling_alert'
                AND n.scheduled_at::date = CURRENT_DATE
          )
    LOOP
        INSERT INTO notification (n_f_id, n_u_id, type, ref_id, message, scheduled_at)
        VALUES (
            rec.bs_f_id,
            rec.f_u_id,
            'kindling_alert',
            rec.bs_id,
            format(
                '⚠️ Mother %s in Cage %s is due on %s. Prepare kindling box! 🐇',
                rec.tag_id,
                COALESCE(rec.cage_label, 'N/A'),
                to_char(rec.expected_delivery, 'Mon DD, YYYY')
            ),
            now()
        );
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- 2. FUNCTION: Generate weaning alerts (3 days before weaning)
-- ============================================================

CREATE OR REPLACE FUNCTION fn_generate_weaning_alerts()
RETURNS void AS $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN
        SELECT
            l.l_id,
            l.l_f_id,
            l.born_alive,
            l.expected_weaning,
            r.tag_id,
            c.label AS cage_label,
            f.f_u_id
        FROM litter l
        JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
        JOIN rabbit r  ON r.r_id  = bs.bs_mother_r_id
        LEFT JOIN cage c ON c.c_id = r.r_c_id
        JOIN farm f    ON f.f_id  = l.l_f_id
        WHERE l.status = 'nursing'
          AND l.expected_weaning BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '3 days'
          AND NOT EXISTS (
              SELECT 1 FROM notification n
              WHERE n.ref_id = l.l_id
                AND n.type = 'weaning_alert'
                AND n.scheduled_at::date = CURRENT_DATE
          )
    LOOP
        INSERT INTO notification (n_f_id, n_u_id, type, ref_id, message, scheduled_at)
        VALUES (
            rec.l_f_id,
            rec.f_u_id,
            'weaning_alert',
            rec.l_id,
            format(
                '🍼 Litter from Mother %s in Cage %s is ready for weaning on %s. %s kits alive.',
                rec.tag_id,
                COALESCE(rec.cage_label, 'N/A'),
                to_char(rec.expected_weaning, 'Mon DD, YYYY'),
                rec.born_alive
            ),
            now()
        );
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- 3. FUNCTION: Check subscription expiry (7 days before)
-- ============================================================

CREATE OR REPLACE FUNCTION fn_generate_subscription_alerts()
RETURNS void AS $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN
        SELECT
            s.s_id,
            s.s_f_id,
            s.expires_at,
            f.f_u_id,
            f.name AS farm_name
        FROM subscription s
        JOIN farm f ON f.f_id = s.s_f_id
        WHERE s.is_system_locked = false
          AND s.expires_at BETWEEN now() AND now() + INTERVAL '7 days'
          AND NOT EXISTS (
              SELECT 1 FROM notification n
              WHERE n.ref_id = s.s_id
                AND n.type = 'subscription_warning'
                AND n.scheduled_at::date = CURRENT_DATE
          )
    LOOP
        INSERT INTO notification (n_f_id, n_u_id, type, ref_id, message, scheduled_at)
        VALUES (
            rec.s_f_id,
            rec.f_u_id,
            'subscription_warning',
            rec.s_id,
            format(
                '⚠️ Your farm "%s" subscription expires on %s. Renew to avoid data lock. 💳',
                rec.farm_name,
                to_char(rec.expires_at, 'Mon DD, YYYY')
            ),
            now()
        );
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- 4. FUNCTION: Overdue re-mating alert (7+ days after weaning, not re-mated)
-- ============================================================

CREATE OR REPLACE FUNCTION fn_generate_remating_overdue_alerts()
RETURNS void AS $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN
        SELECT
            bs.bs_id,
            bs.bs_f_id,
            r.r_id,
            r.tag_id,
            c.label AS cage_label,
            l.weaning_date,
            (CURRENT_DATE - l.weaning_date) AS days_since_weaning,
            f.f_u_id
        FROM litter l
        JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
        JOIN rabbit r  ON r.r_id  = bs.bs_mother_r_id
        LEFT JOIN cage c ON c.c_id = r.r_c_id
        JOIN farm f    ON f.f_id  = l.l_f_id
        WHERE l.status = 'weaned'
          AND l.weaning_date IS NOT NULL
          AND l.weaning_date <= CURRENT_DATE - INTERVAL '7 days'
          -- Mother has NO active pregnancy (not yet re-mated)
          AND NOT EXISTS (
              SELECT 1 FROM breeding_session bs2
              WHERE bs2.bs_mother_r_id = r.r_id
                AND bs2.status IN ('mated', 'pregnant')
          )
          -- Don't spam: max 1 overdue alert per day per mother
          AND NOT EXISTS (
              SELECT 1 FROM notification n
              WHERE n.ref_id = bs.bs_id
                AND n.type = 'remating_overdue'
                AND n.scheduled_at::date = CURRENT_DATE
          )
    LOOP
        INSERT INTO notification (n_f_id, n_u_id, type, ref_id, message, scheduled_at)
        VALUES (
            rec.bs_f_id,
            rec.f_u_id,
            'remating_overdue',
            rec.bs_id,
            format(
                '🚨 Mother %s (Cage %s) has NOT been re-mated! Weaned %s days ago on %s. Please re-mate ASAP.',
                rec.tag_id,
                COALESCE(rec.cage_label, 'N/A'),
                rec.days_since_weaning,
                to_char(rec.weaning_date, 'Mon DD, YYYY')
            ),
            now()
        );
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- 5. MASTER FUNCTION: Run all alert generators
-- ============================================================

CREATE OR REPLACE FUNCTION fn_run_daily_alerts()
RETURNS void AS $$
BEGIN
    PERFORM fn_generate_kindling_alerts();
    PERFORM fn_generate_weaning_alerts();
    PERFORM fn_generate_subscription_alerts();
    PERFORM fn_generate_remating_overdue_alerts();
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- 5. SCHEDULE: Daily at 6:00 AM UTC (8:00 AM Cairo time)
-- ============================================================

SELECT cron.schedule(
    'daily-alert-check',           -- job name
    '0 6 * * *',                   -- 6 AM UTC = 8 AM Cairo (UTC+2)
    $$SELECT fn_run_daily_alerts()$$
);

-- ============================================================
-- 6. KEEP-ALIVE: Prevent Supabase free tier from pausing
-- ============================================================

SELECT cron.schedule(
    'keep-alive',
    '0 12 * * *',                  -- noon UTC, daily
    $$SELECT 1$$                   -- lightweight ping
);

-- ============================================================
-- VERIFY: List all scheduled jobs
-- ============================================================
-- SELECT * FROM cron.job;
