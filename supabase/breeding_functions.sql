-- ============================================================
-- Rabbitry SaaS — Transaction-Safe Breeding Functions
-- FIX #1 (Critical): Deterministic unique offspring tag_id
-- FIX #3 (High): All multi-step writes are atomic (single transaction)
-- Run AFTER schema.sql + helpers.sql
-- ============================================================

-- ============================================================
-- 1. MATING — Atomic: creates breeding session
-- ============================================================

CREATE OR REPLACE FUNCTION fn_process_mating(
    p_farm_id       UUID,
    p_tag_id        TEXT,
    p_mating_date   DATE,
    p_gestation_days INT DEFAULT 31
)
RETURNS JSONB AS $$
DECLARE
    v_rabbit_id     UUID;
    v_cage_label    TEXT;
    v_expected      DATE;
    v_bs_id         UUID;
BEGIN
    -- Find rabbit
    SELECT r.r_id, COALESCE(c.label, 'N/A')
    INTO v_rabbit_id, v_cage_label
    FROM rabbit r
    LEFT JOIN cage c ON c.c_id = r.r_c_id
    WHERE r.tag_id = p_tag_id AND r.r_f_id = p_farm_id;

    IF v_rabbit_id IS NULL THEN
        RETURN jsonb_build_object('error', format('Rabbit "%s" not found.', p_tag_id));
    END IF;

    -- Check no active pregnancy
    IF EXISTS (
        SELECT 1 FROM breeding_session
        WHERE bs_mother_r_id = v_rabbit_id AND status IN ('mated', 'pregnant')
    ) THEN
        RETURN jsonb_build_object('error', format('%s already has an active pregnancy.', p_tag_id));
    END IF;

    v_expected := p_mating_date + p_gestation_days;

    INSERT INTO breeding_session (bs_f_id, bs_mother_r_id, mating_date, expected_delivery, status)
    VALUES (p_farm_id, v_rabbit_id, p_mating_date, v_expected, 'pregnant')
    RETURNING bs_id INTO v_bs_id;

    RETURN jsonb_build_object(
        'message', format('✅ Mating logged for %s (Cage %s). Expected delivery: %s 🐇', p_tag_id, v_cage_label, v_expected),
        'breeding_session_id', v_bs_id,
        'expected_delivery', v_expected
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;


-- ============================================================
-- 2. BIRTH — Atomic: updates session + creates litter
-- ============================================================

CREATE OR REPLACE FUNCTION fn_process_birth(
    p_farm_id       UUID,
    p_tag_id        TEXT,
    p_delivery_date DATE,
    p_born_alive    INT,
    p_born_dead     INT DEFAULT 0,
    p_weaning_days  INT DEFAULT 30
)
RETURNS JSONB AS $$
DECLARE
    v_rabbit_id     UUID;
    v_cage_label    TEXT;
    v_bs_id         UUID;
    v_litter_id     UUID;
    v_expected_wean DATE;
BEGIN
    -- Find rabbit
    SELECT r.r_id, COALESCE(c.label, 'N/A')
    INTO v_rabbit_id, v_cage_label
    FROM rabbit r
    LEFT JOIN cage c ON c.c_id = r.r_c_id
    WHERE r.tag_id = p_tag_id AND r.r_f_id = p_farm_id;

    IF v_rabbit_id IS NULL THEN
        RETURN jsonb_build_object('error', format('Rabbit "%s" not found.', p_tag_id));
    END IF;

    -- Find active pregnancy
    SELECT bs_id INTO v_bs_id
    FROM breeding_session
    WHERE bs_mother_r_id = v_rabbit_id AND status IN ('mated', 'pregnant')
    ORDER BY mating_date DESC LIMIT 1;

    IF v_bs_id IS NULL THEN
        RETURN jsonb_build_object('error', format('No active pregnancy for %s. Log a mating first!', p_tag_id));
    END IF;

    v_expected_wean := p_delivery_date + p_weaning_days;

    -- Atomic: update session + create litter
    UPDATE breeding_session
    SET actual_delivery = p_delivery_date, status = 'delivered'
    WHERE bs_id = v_bs_id;

    INSERT INTO litter (l_f_id, l_bs_id, born_alive, born_dead, expected_weaning, status)
    VALUES (p_farm_id, v_bs_id, p_born_alive, p_born_dead, v_expected_wean, 'nursing')
    RETURNING l_id INTO v_litter_id;

    RETURN jsonb_build_object(
        'message', format('✅ Birth: %s → %s alive%s. Weaning: %s 🍼',
            p_tag_id, p_born_alive,
            CASE WHEN p_born_dead > 0 THEN format(', %s dead 💀', p_born_dead) ELSE '' END,
            v_expected_wean),
        'litter_id', v_litter_id,
        'expected_weaning', v_expected_wean
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;


-- ============================================================
-- 3. WEANING — Atomic: updates litter + creates offspring
--    with DETERMINISTIC UNIQUE tag_id: {mother}-L{n}-K{n}
-- ============================================================

CREATE OR REPLACE FUNCTION fn_process_weaning(
    p_farm_id       UUID,
    p_user_id       UUID,
    p_tag_id        TEXT,
    p_weaning_date  DATE,
    p_weaned_count  INT DEFAULT NULL
)
RETURNS JSONB AS $$
DECLARE
    v_rabbit_id     UUID;
    v_cage_label    TEXT;
    v_litter_id     UUID;
    v_bs_id         UUID;
    v_born_alive    INT;
    v_weaned        INT;
    v_litter_seq    INT;
    i               INT;
    v_kit_tag       TEXT;
BEGIN
    -- Find rabbit
    SELECT r.r_id, COALESCE(c.label, 'N/A')
    INTO v_rabbit_id, v_cage_label
    FROM rabbit r
    LEFT JOIN cage c ON c.c_id = r.r_c_id
    WHERE r.tag_id = p_tag_id AND r.r_f_id = p_farm_id;

    IF v_rabbit_id IS NULL THEN
        RETURN jsonb_build_object('error', format('Rabbit "%s" not found.', p_tag_id));
    END IF;

    -- Find nursing litter
    SELECT l.l_id, l.l_bs_id, l.born_alive
    INTO v_litter_id, v_bs_id, v_born_alive
    FROM litter l
    JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
    WHERE bs.bs_mother_r_id = v_rabbit_id AND l.status = 'nursing'
    ORDER BY l.created_at DESC LIMIT 1;

    IF v_litter_id IS NULL THEN
        RETURN jsonb_build_object('error', format('No nursing litter for %s.', p_tag_id));
    END IF;

    v_weaned := COALESCE(p_weaned_count, v_born_alive);

    -- Calculate litter sequence for this mother (how many litters has she had?)
    SELECT COUNT(*) INTO v_litter_seq
    FROM litter l
    JOIN breeding_session bs ON bs.bs_id = l.l_bs_id
    WHERE bs.bs_mother_r_id = v_rabbit_id;

    -- Atomic: update litter + create offspring + create notification
    UPDATE litter
    SET weaned_count = v_weaned, weaning_date = p_weaning_date, status = 'weaned'
    WHERE l_id = v_litter_id;

    -- Create offspring with DETERMINISTIC UNIQUE tag_id: {mother}-L{litter_seq}-K{kit_num}
    -- e.g. "1A-L1-K1", "1A-L1-K2", ..., "1A-L2-K1" (second litter)
    FOR i IN 1..v_weaned LOOP
        v_kit_tag := format('%s-L%s-K%s', p_tag_id, v_litter_seq, i);
        INSERT INTO rabbit (r_f_id, r_parent_l_id, tag_id, gender, status)
        VALUES (p_farm_id, v_litter_id, v_kit_tag, 'female', 'growing');
    END LOOP;

    -- Re-mating reminder
    INSERT INTO notification (n_f_id, n_u_id, type, ref_id, message, scheduled_at)
    VALUES (
        p_farm_id, p_user_id, 'remating_reminder', v_bs_id,
        format('🔁 Mother %s (Cage %s) can be re-mated. %s kits weaned.', p_tag_id, v_cage_label, v_weaned),
        now()
    );

    RETURN jsonb_build_object(
        'message', format('✅ %s kits weaned from %s. Mother ready for re-mating! 🔁', v_weaned, p_tag_id),
        'litter_id', v_litter_id,
        'offspring_count', v_weaned,
        'tag_pattern', format('%s-L%s-K{1..%s}', p_tag_id, v_litter_seq, v_weaned)
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
