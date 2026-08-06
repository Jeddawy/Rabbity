-- ============================================================
-- Rabbitry SaaS — SQL Helper Functions
-- Run AFTER schema.sql, used by n8n workflow
-- ============================================================

-- ============================================================
-- 1. Lookup user by Telegram ID (called by n8n node "1. Lookup User")
-- Returns: u_id, email, role, f_id (first farm), farm name
-- ============================================================

CREATE OR REPLACE FUNCTION fn_check_user_by_telegram(p_telegram_id TEXT)
RETURNS TABLE (
    u_id       UUID,
    email      TEXT,
    role       user_role,
    f_id       UUID,
    farm_name  TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        u.u_id,
        u.email,
        u.role,
        f.f_id,
        f.name AS farm_name
    FROM "user" u
    JOIN farm f ON f.f_u_id = u.u_id
    WHERE u.telegram_id = p_telegram_id
    LIMIT 1;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================================
-- 2. Check subscription status (called by n8n node "3. Check Subscription")
-- Returns: is_system_locked, tier, expires_at
-- ============================================================

CREATE OR REPLACE FUNCTION fn_check_subscription(p_farm_id UUID)
RETURNS TABLE (
    is_system_locked BOOLEAN,
    tier             subscription_tier,
    expires_at       TIMESTAMPTZ
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        s.is_system_locked,
        s.tier,
        s.expires_at
    FROM subscription s
    WHERE s.s_f_id = p_farm_id
    LIMIT 1;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================================
-- 3. Daily summary generator (called by pg_cron via fn_run_daily_alerts)
-- ============================================================

CREATE OR REPLACE FUNCTION fn_generate_daily_summary()
RETURNS void AS $$
DECLARE
    rec RECORD;
BEGIN
    FOR rec IN
        SELECT
            f.f_id,
            f.f_u_id,
            f.name AS farm_name,
            COALESCE(SUM(CASE WHEN fl.type = 'income'  THEN fl.fl_total_price END), 0) AS today_income,
            COALESCE(SUM(CASE WHEN fl.type = 'expense' THEN fl.fl_total_price END), 0) AS today_expense,
            COUNT(fl.fl_id) AS tx_count
        FROM farm f
        LEFT JOIN farm_ledger fl
            ON fl.fl_f_id = f.f_id
            AND fl.created_at::date = CURRENT_DATE
        GROUP BY f.f_id, f.f_u_id, f.name
        HAVING COUNT(fl.fl_id) > 0   -- only if there were transactions today
    LOOP
        INSERT INTO notification (n_f_id, n_u_id, type, message, scheduled_at)
        VALUES (
            rec.f_id,
            rec.f_u_id,
            'daily_summary',
            format(
                '📊 Daily Summary for %s:%s• %s transactions today%s• Income: +%s EGP%s• Expense: -%s EGP%s• Net: %s EGP',
                rec.farm_name, chr(10),
                rec.tx_count, chr(10),
                rec.today_income, chr(10),
                rec.today_expense, chr(10),
                rec.today_income - rec.today_expense
            ),
            now()
        );
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- 4. Update the master alert function to include daily summary
-- ============================================================

CREATE OR REPLACE FUNCTION fn_run_daily_alerts()
RETURNS void AS $$
BEGIN
    PERFORM fn_generate_kindling_alerts();
    PERFORM fn_generate_weaning_alerts();
    PERFORM fn_generate_subscription_alerts();
    PERFORM fn_generate_daily_summary();
END;
$$ LANGUAGE plpgsql;
