-- ============================================================
-- Rabbitry SaaS — Row Level Security (RLS) Policies
-- FIX #2 (Critical): Prevents cross-tenant data exposure
-- Run AFTER schema.sql
-- ============================================================

-- Enable RLS on all tenant-scoped tables
ALTER TABLE farm            ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscription    ENABLE ROW LEVEL SECURITY;
ALTER TABLE cage            ENABLE ROW LEVEL SECURITY;
ALTER TABLE rabbit          ENABLE ROW LEVEL SECURITY;
ALTER TABLE breeding_session ENABLE ROW LEVEL SECURITY;
ALTER TABLE litter          ENABLE ROW LEVEL SECURITY;
ALTER TABLE farm_ledger     ENABLE ROW LEVEL SECURITY;
ALTER TABLE sensor_log      ENABLE ROW LEVEL SECURITY;
ALTER TABLE notification    ENABLE ROW LEVEL SECURITY;

-- ============================================================
-- HELPER: Get current user's farm IDs from JWT
-- ============================================================

CREATE OR REPLACE FUNCTION auth_user_farm_ids()
RETURNS SETOF UUID AS $$
    SELECT f.f_id
    FROM farm f
    WHERE f.f_u_id = auth.uid()
$$ LANGUAGE sql SECURITY DEFINER STABLE;

-- ============================================================
-- POLICIES
-- ============================================================

-- FARM: users can only see/modify their own farms
CREATE POLICY farm_isolation ON farm
    USING (f_u_id = auth.uid())
    WITH CHECK (f_u_id = auth.uid());

-- SUBSCRIPTION: only visible for user's farms
CREATE POLICY sub_isolation ON subscription
    USING (s_f_id IN (SELECT auth_user_farm_ids()));

-- CAGE: scoped to user's farms
CREATE POLICY cage_isolation ON cage
    FOR ALL USING (c_f_id IN (SELECT auth_user_farm_ids()))
    WITH CHECK (c_f_id IN (SELECT auth_user_farm_ids()));

-- RABBIT: scoped to user's farms
CREATE POLICY rabbit_isolation ON rabbit
    FOR ALL USING (r_f_id IN (SELECT auth_user_farm_ids()))
    WITH CHECK (r_f_id IN (SELECT auth_user_farm_ids()));

-- BREEDING_SESSION: scoped to user's farms
CREATE POLICY bs_isolation ON breeding_session
    FOR ALL USING (bs_f_id IN (SELECT auth_user_farm_ids()))
    WITH CHECK (bs_f_id IN (SELECT auth_user_farm_ids()));

-- LITTER: scoped to user's farms
CREATE POLICY litter_isolation ON litter
    FOR ALL USING (l_f_id IN (SELECT auth_user_farm_ids()))
    WITH CHECK (l_f_id IN (SELECT auth_user_farm_ids()));

-- FARM_LEDGER: scoped to user's farms
CREATE POLICY ledger_isolation ON farm_ledger
    FOR ALL USING (fl_f_id IN (SELECT auth_user_farm_ids()))
    WITH CHECK (fl_f_id IN (SELECT auth_user_farm_ids()));

-- SENSOR_LOG: scoped to user's farms
CREATE POLICY sensor_isolation ON sensor_log
    FOR ALL USING (sl_f_id IN (SELECT auth_user_farm_ids()))
    WITH CHECK (sl_f_id IN (SELECT auth_user_farm_ids()));

-- NOTIFICATION: users can only see their own notifications
CREATE POLICY notif_isolation ON notification
    FOR ALL USING (n_u_id = auth.uid())
    WITH CHECK (n_u_id = auth.uid());

-- ============================================================
-- SERVICE ROLE BYPASS
-- pg_cron and Edge Functions use the service_role key,
-- which bypasses RLS by default in Supabase. No extra config needed.
-- ============================================================
