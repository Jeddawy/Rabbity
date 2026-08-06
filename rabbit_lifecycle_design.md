# Rabbitry Management System — Complete Lifecycle Design

---

## 🐇 Rabbit Lifecycle States

```
[Ready] → [Mated] → [10d: Pregnancy Check] → [Pregnant] → [31d: Delivery]
                                                                            ↓
[Weaned] ← [Kids Taken] ← [30d: Weaning] ← [Nursing] ← [Born]
                                        ↓
                              [7d: Ready to Mate Again] ← [Post-Birth]
```

---

## 📊 Database Schema (Enhanced)

### Core Tables

```sql
-- RABBIT: The central entity
CREATE TYPE rabbit_status AS ENUM ('ready', 'mated', 'pregnant', 'nursing', 'weaned', 'sold', 'dead');
CREATE TYPE rabbit_gender AS ENUM ('doe', 'buck');

CREATE TABLE rabbit (
    r_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    r_f_id UUID NOT NULL REFERENCES farm(f_id),
    r_c_id UUID REFERENCES cage(c_id), -- nullable when not in cage
    
    tag_id VARCHAR(20) NOT NULL, -- "1C", "A5", etc.
    gender rabbit_gender NOT NULL,
    
    birth_date DATE, -- for does, when born
    mother_id UUID REFERENCES rabbit(r_id), -- for tracking lineage
    breed VARCHAR(50),
    
    current_status rabbit_status DEFAULT 'ready',
    
    -- Current breeding info (denormalized for quick queries)
    current_bs_id UUID REFERENCES breeding_session(bs_id),
    last_mating_date DATE,
    last_birth_date DATE,
    last_weaning_date DATE,
    
    weight_kg DECIMAL(5,2), -- current weight
    last_weight_date DATE,
    
    is_active BOOLEAN DEFAULT true, -- soft delete
    
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- BREEDING_SESSION: Tracks each mating attempt
CREATE TYPE breeding_status AS ENUM ('mated', 'confirmed_pregnant', 'confirmed_not_pregnant', 'delivered', 'failed');

CREATE TABLE breeding_session (
    bs_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    bs_f_id UUID NOT NULL REFERENCES farm(f_id),
    
    mother_r_id UUID REFERENCES rabbit(r_id), -- the doe
    buck_r_id UUID REFERENCES rabbit(r_id), -- the buck used
    
    mating_date DATE NOT NULL,
    
    -- Pregnancy check (10 days post-mating)
    pregnancy_check_date DATE GENERATED ALWAYS AS (mating_date + INTERVAL '10 days') STORED,
    pregnancy_status breeding_status DEFAULT 'mated',
    pregnancy_checked_at TIMESTAMPTZ,
    
    -- Gestation (31 days)
    expected_delivery DATE GENERATED ALWAYS AS (mating_date + INTERVAL '31 days') STORED,
    actual_delivery DATE,
    
    -- Notes
    notes TEXT,
    
    created_at TIMESTAMPTZ DEFAULT now()
);

-- LITTER: Each birth event
CREATE TABLE litter (
    l_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    l_f_id UUID NOT NULL REFERENCES farm(f_id),
    l_bs_id UUID REFERENCES breeding_session(bs_id),
    l_mother_r_id UUID REFERENCES rabbit(r_id),
    
    birth_date DATE NOT NULL,
    born_alive INT NOT NULL,
    born_dead INT DEFAULT 0,
    
    -- Weaning (30 days post-birth)
    expected_weaning_date DATE GENERATED ALWAYS AS (birth_date + INTERVAL '30 days') STORED,
    actual_weaning_date DATE,
    weaned_count INT,
    
    status TEXT DEFAULT 'nursing', -- nursing, weaned, partial
    
    created_at TIMESTAMPTZ DEFAULT now()
);

-- WEIGHT_LOG: Track offspring growth
CREATE TABLE weight_log (
    wl_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    wl_f_id UUID NOT NULL REFERENCES farm(f_id),
    wl_rabbit_id UUID REFERENCES rabbit(r_id),
    wl_litter_id UUID REFERENCES litter(l_id), -- can log by litter
    
    recorded_date DATE NOT NULL,
    weight_kg DECIMAL(5,2) NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT now()
);

-- NOTIFICATION: Scheduled alerts
CREATE TYPE notification_type AS ENUM (
    'pregnancy_check',      -- 10 days after mating
    'kindling_reminder',   -- 31 days - 7 days before delivery
    'post_birth_mate',     -- 7 days after birth
    'weaning_due',         -- 30 days after birth
    'weight_check',        -- for offspring growth tracking
    'growth_alert'         -- weight milestones
);

CREATE TABLE notification (
    n_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    n_f_id UUID NOT NULL REFERENCES farm(f_id),
    n_rabbit_id UUID REFERENCES rabbit(r_id), -- the doe
    n_litter_id UUID REFERENCES litter(l_id),
    
    type notification_type NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    
    scheduled_for TIMESTAMPTZ NOT NULL,
    is_sent BOOLEAN DEFAULT false,
    sent_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT now()
);
```

---

## 🔔 Notification Schedule (The Logic You Wanted)

| Event | Trigger | Alert Time |
|-------|---------|------------|
| **1. Pregnancy Check** | After mating | +10 days → "Is 1C pregnant? Reply: yes/no" |
| **2. Kindling Alert** | If pregnant | +24 days → "Expected birth in 7 days" |
| **3. Birth Recording** | Owner reports birth | Owner types "1C gave birth 7" |
| **4. Post-Birth Mate** | After birth | +7 days → "Ready to mate again" |
| **5. Weaning Check** | 30 days after birth | "Ready to wean kits from 1C?" |
| **6. Weight Tracking** | For each offspring | +14 days, +30 days, +60 days → "Weigh kits?" |

### Flow Diagram

```mermaid
flowchart TD
    A[Doe Ready] --> B{Mating}
    B -->|Yes| C[Status: Mated]
    C --> D[+10 days]
    D --> E{Is Pregnant?}
    E -->|Yes| F[Status: Pregnant]
    E -->|No| G[Reset to Ready]
    G -->|After 10 days| D
    F --> H[+24 days]
    H --> I[Alert: Kindling in 7 days]
    I --> J[+31 days]
    J --> K{Birth}
    K -->|7 born| L[Status: Nursing]
    L --> M[+7 days]
    M --> N[Alert: Ready to mate]
    N --> B
    K --> O[+30 days]
    O --> P{Weaning}
    P -->|Yes| Q[Status: Weaned]
    Q --> M
```

---

## ⚖️ Weight Tracking Schedule

| Age | Target Weight | Action |
|-----|---------------|--------|
| Birth | ~50-80g | Record at birth |
| 14 days | ~200g | First weight check |
| 30 days (weaning) | ~400-600g | Pre-weaning weight |
| 60 days | ~1.5-2 kg | Growth check |
| 90 days | ~2.5-3 kg | Ready for sale |

---

## 📱 Telegram Bot Commands

```
# Mating
"mate 1C with 2A today"        → Create breeding_session, status=mated, schedule pregnancy_check
"mate 1C today"                 → Uses default buck or asks

# Pregnancy Check (triggered by cron)
"هل 1C حامل؟"                  → User replies yes/no → updates status

# Birth
"1C gave birth 7"              → Create litter, update status to nursing
"1C gave birth 7 alive 1 dead" → Include dead count

# Weaning
"weaned 7 from 1C"             → Update litter, create offspring rabbits, schedule next mate alert
"take kids from 1C"            → Same

# Offspring
"add 7 kits from 1C"           → Create 7 new rabbit records linked to mother

# Weight
"weigh 1C"                     → Record current weight
"weigh kits from 1C"           → Batch weight for litter
```

---

## 📋 Implementation Priority

### Phase 1: Core Breeding (Week 1)
- [ ] Rabbit table with full lifecycle fields
- [ ] Breeding session tracking
- [ ] Litter management
- [ ] Basic status updates

### Phase 2: Notifications (Week 2)
- [ ] pg_cron jobs for each alert type
- [ ] Notification table & scheduling logic
- [ ] Telegram alert delivery

### Phase 3: Weight Tracking (Week 3)
- [ ] Weight log table
- [ ] Growth schedule alerts
- [ ] Dashboard view

### Phase 4: Analytics (Week 4)
- [ ] Breeding efficiency reports
- [ ] Mortality tracking
- [ ] Financial integration

---

Want me to generate the full SQL schema file ready for Supabase?