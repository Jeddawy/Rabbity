-- ============================================================
-- Rabbitry SaaS — Schema v1.5
-- Supabase / PostgreSQL
-- ============================================================
-- Improvements over ERD v1.4:
--   • Timestamps (created_at, updated_at) on all tables
--   • NOTIFICATION table for automated alerts
--   • quantity_unit on FARM_LEDGER
--   • weight_kg, birth_date on RABBIT
--   • weaned_count, weaning_date on LITTER
--   • Expanded breeding_session status enum
--   • Indexes for performance
-- ============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";    -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "pg_cron";     -- scheduled jobs
CREATE EXTENSION IF NOT EXISTS "pg_net";      -- HTTP calls from SQL

-- ============================================================
-- ENUM TYPES
-- ============================================================

CREATE TYPE user_role AS ENUM ('admin', 'manager', 'supervisor');

CREATE TYPE subscription_tier AS ENUM ('basic', 'pro', 'ultra');

CREATE TYPE cage_zone AS ENUM ('production', 'fattening', 'quarantine');

CREATE TYPE rabbit_gender AS ENUM ('male', 'female');

CREATE TYPE rabbit_status AS ENUM ('active', 'growing', 'sold', 'deceased', 'archived');

CREATE TYPE breeding_status AS ENUM ('mated', 'pregnant', 'delivered', 'failed', 'cancelled');

CREATE TYPE litter_status AS ENUM ('nursing', 'weaned', 'sold', 'partial_loss');

CREATE TYPE ledger_type AS ENUM ('income', 'expense');

CREATE TYPE ledger_category AS ENUM ('feed', 'medicine', 'sales', 'utility', 'labor', 'equipment', 'other');

CREATE TYPE quantity_unit AS ENUM ('KG', 'units', 'bags', 'liters');

CREATE TYPE notification_type AS ENUM (
    'kindling_alert',
    'weaning_alert',
    'remating_reminder',
    'remating_overdue',
    'subscription_warning',
    'daily_summary'
);

-- ============================================================
-- HELPER: auto-update updated_at
-- ============================================================

CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ============================================================
-- TABLE: USER
-- ============================================================

CREATE TABLE "user" (
    u_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email        TEXT UNIQUE NOT NULL,
    telegram_id  TEXT UNIQUE,
    full_name    TEXT,
    role         user_role NOT NULL DEFAULT 'supervisor',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_user_updated_at
    BEFORE UPDATE ON "user"
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- TABLE: FARM
-- ============================================================

CREATE TABLE farm (
    f_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    f_u_id       UUID NOT NULL REFERENCES "user"(u_id) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    location     TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_farm_user ON farm(f_u_id);

CREATE TRIGGER trg_farm_updated_at
    BEFORE UPDATE ON farm
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- TABLE: SUBSCRIPTION (1:1 with FARM)
-- ============================================================

CREATE TABLE subscription (
    s_id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    s_f_id            UUID NOT NULL UNIQUE REFERENCES farm(f_id) ON DELETE CASCADE,
    tier              subscription_tier NOT NULL DEFAULT 'basic',
    is_system_locked  BOOLEAN NOT NULL DEFAULT false,
    expires_at        TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_subscription_updated_at
    BEFORE UPDATE ON subscription
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- TABLE: CAGE
-- ============================================================

CREATE TABLE cage (
    c_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    c_f_id       UUID NOT NULL REFERENCES farm(f_id) ON DELETE CASCADE,
    label        TEXT NOT NULL,                  -- e.g. "1A", "1B", "1C"
    zone         cage_zone NOT NULL DEFAULT 'production',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE(c_f_id, label)   -- no duplicate labels within a farm
);

CREATE INDEX idx_cage_farm ON cage(c_f_id);

CREATE TRIGGER trg_cage_updated_at
    BEFORE UPDATE ON cage
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- TABLE: RABBIT
-- ============================================================

CREATE TABLE rabbit (
    r_id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    r_f_id                UUID NOT NULL REFERENCES farm(f_id) ON DELETE CASCADE,
    r_c_id                UUID REFERENCES cage(c_id) ON DELETE SET NULL,  -- can be unassigned
    r_parent_l_id         UUID,                         -- FK added after LITTER is created
    tag_id                TEXT NOT NULL,                 -- human ID: "1C", "A5"
    gender                rabbit_gender NOT NULL,
    status                rabbit_status NOT NULL DEFAULT 'active',
    is_operational_locked BOOLEAN NOT NULL DEFAULT false, -- medical lock
    weight_kg             NUMERIC(6,2),
    birth_date            DATE,
    last_weighed_at       TIMESTAMPTZ,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now(),

    UNIQUE(r_f_id, tag_id)  -- no duplicate tags within a farm
);

CREATE INDEX idx_rabbit_farm ON rabbit(r_f_id);
CREATE INDEX idx_rabbit_cage ON rabbit(r_c_id);
CREATE INDEX idx_rabbit_tag  ON rabbit(r_f_id, tag_id);

CREATE TRIGGER trg_rabbit_updated_at
    BEFORE UPDATE ON rabbit
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- TABLE: BREEDING_SESSION
-- ============================================================

CREATE TABLE breeding_session (
    bs_id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bs_f_id             UUID NOT NULL REFERENCES farm(f_id) ON DELETE CASCADE,
    bs_mother_r_id      UUID NOT NULL REFERENCES rabbit(r_id) ON DELETE CASCADE,
    bs_buck_r_id        UUID REFERENCES rabbit(r_id) ON DELETE SET NULL,
    mating_date         DATE NOT NULL,
    expected_delivery   DATE NOT NULL,              -- auto: mating_date + 31 days
    actual_delivery     DATE,                       -- filled on birth event
    status              breeding_status NOT NULL DEFAULT 'mated',
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_bs_farm    ON breeding_session(bs_f_id);
CREATE INDEX idx_bs_mother  ON breeding_session(bs_mother_r_id);
CREATE INDEX idx_bs_status  ON breeding_session(status);
CREATE INDEX idx_bs_delivery ON breeding_session(expected_delivery);

CREATE TRIGGER trg_bs_updated_at
    BEFORE UPDATE ON breeding_session
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- TABLE: LITTER
-- ============================================================

CREATE TABLE litter (
    l_id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    l_f_id             UUID NOT NULL REFERENCES farm(f_id) ON DELETE CASCADE,
    l_bs_id            UUID NOT NULL UNIQUE REFERENCES breeding_session(bs_id) ON DELETE CASCADE,
    born_alive         INT NOT NULL DEFAULT 0,
    born_dead          INT NOT NULL DEFAULT 0,
    weaned_count       INT,                         -- filled on weaning event
    expected_weaning   DATE,                        -- auto: actual_delivery + 30 days
    weaning_date       DATE,                        -- filled on weaning event
    status             litter_status NOT NULL DEFAULT 'nursing',
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_litter_farm ON litter(l_f_id);
CREATE INDEX idx_litter_bs   ON litter(l_bs_id);
CREATE INDEX idx_litter_weaning ON litter(expected_weaning);

CREATE TRIGGER trg_litter_updated_at
    BEFORE UPDATE ON litter
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- Now add the FK from RABBIT to LITTER for offspring tracking
ALTER TABLE rabbit
    ADD CONSTRAINT fk_rabbit_parent_litter
    FOREIGN KEY (r_parent_l_id) REFERENCES litter(l_id) ON DELETE SET NULL;

-- ============================================================
-- TABLE: FARM_LEDGER
-- ============================================================

CREATE TABLE farm_ledger (
    fl_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fl_f_id          UUID NOT NULL REFERENCES farm(f_id) ON DELETE CASCADE,
    fl_l_id          UUID REFERENCES litter(l_id) ON DELETE SET NULL,  -- optional: link to litter
    type             ledger_type NOT NULL,
    category         ledger_category NOT NULL,
    fl_total_price   NUMERIC(12,2) NOT NULL,        -- total money (EGP)
    fl_unit_price    NUMERIC(10,2),                  -- price per kilo/unit
    fl_quantity      NUMERIC(10,2),                  -- total weight/count
    fl_quantity_unit quantity_unit,                   -- KG, units, bags, liters
    fl_item_count    INT,                            -- count (e.g. 60 rabbits)
    description      TEXT,
    logged_by        UUID REFERENCES "user"(u_id),   -- who entered this
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_ledger_farm     ON farm_ledger(fl_f_id);
CREATE INDEX idx_ledger_type     ON farm_ledger(type);
CREATE INDEX idx_ledger_category ON farm_ledger(category);
CREATE INDEX idx_ledger_date     ON farm_ledger(created_at);
CREATE INDEX idx_ledger_litter   ON farm_ledger(fl_l_id);

CREATE TRIGGER trg_ledger_updated_at
    BEFORE UPDATE ON farm_ledger
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ============================================================
-- TABLE: SENSOR_LOG (IoT / environmental monitoring)
-- ============================================================

CREATE TABLE sensor_log (
    sl_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sl_f_id      UUID NOT NULL REFERENCES farm(f_id) ON DELETE CASCADE,
    sensor_type  TEXT,                               -- 'temperature', 'humidity', etc.
    value        NUMERIC(8,2) NOT NULL,
    recorded_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_sensor_farm ON sensor_log(sl_f_id);
CREATE INDEX idx_sensor_time ON sensor_log(recorded_at);

-- ============================================================
-- TABLE: NOTIFICATION (alerts engine)
-- ============================================================

CREATE TABLE notification (
    n_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    n_f_id        UUID NOT NULL REFERENCES farm(f_id) ON DELETE CASCADE,
    n_u_id        UUID NOT NULL REFERENCES "user"(u_id) ON DELETE CASCADE,
    type          notification_type NOT NULL,
    ref_id        UUID,                              -- optional: bs_id, l_id, or s_id
    message       TEXT NOT NULL,
    is_sent       BOOLEAN NOT NULL DEFAULT false,
    scheduled_at  TIMESTAMPTZ NOT NULL,
    sent_at       TIMESTAMPTZ,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_notification_farm   ON notification(n_f_id);
CREATE INDEX idx_notification_user   ON notification(n_u_id);
CREATE INDEX idx_notification_unsent ON notification(is_sent) WHERE is_sent = false;

-- ============================================================
-- VIEWS (for dashboard queries)
-- ============================================================

-- Active pregnancies with countdown
CREATE VIEW v_active_pregnancies AS
SELECT
    bs.bs_id,
    bs.bs_f_id,
    r.tag_id           AS mother_tag,
    c.label            AS cage_label,
    bs.mating_date,
    bs.expected_delivery,
    bs.expected_delivery - CURRENT_DATE AS days_remaining,
    bs.status
FROM breeding_session bs
JOIN rabbit r  ON r.r_id  = bs.bs_mother_r_id
LEFT JOIN cage c ON c.c_id = r.r_c_id
WHERE bs.status IN ('mated', 'pregnant')
ORDER BY bs.expected_delivery;

-- Monthly P&L summary
CREATE VIEW v_monthly_pnl AS
SELECT
    fl_f_id,
    DATE_TRUNC('month', created_at)     AS month,
    SUM(CASE WHEN type = 'income'  THEN fl_total_price ELSE 0 END) AS total_income,
    SUM(CASE WHEN type = 'expense' THEN fl_total_price ELSE 0 END) AS total_expense,
    SUM(CASE WHEN type = 'income'  THEN fl_total_price ELSE 0 END) -
    SUM(CASE WHEN type = 'expense' THEN fl_total_price ELSE 0 END) AS net_profit
FROM farm_ledger
GROUP BY fl_f_id, DATE_TRUNC('month', created_at)
ORDER BY month DESC;

-- ============================================================
-- DONE
-- ============================================================
