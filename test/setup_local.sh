#!/bin/bash
# ============================================================
# Rabbitry — Local Test Environment Setup
# Runs PostgreSQL in Docker + loads all SQL files
# ============================================================

set -e

DB_NAME="rabbitry"
DB_USER="postgres"
DB_PASS="rabbitry123"
DB_PORT="5432"
CONTAINER_NAME="rabbitry-db"

echo "🐇 Rabbitry Local Test Environment"
echo "==================================="

# 1. Start PostgreSQL in Docker
echo ""
echo "📦 Starting PostgreSQL in Docker..."
docker rm -f $CONTAINER_NAME 2>/dev/null || true

docker run -d \
  --name $CONTAINER_NAME \
  -e POSTGRES_DB=$DB_NAME \
  -e POSTGRES_USER=$DB_USER \
  -e POSTGRES_PASSWORD=$DB_PASS \
  -p $DB_PORT:5432 \
  postgres:16-alpine

echo "⏳ Waiting for PostgreSQL to start..."
sleep 3

# Wait until ready
until docker exec $CONTAINER_NAME pg_isready -U $DB_USER -d $DB_NAME > /dev/null 2>&1; do
  sleep 1
done
echo "✅ PostgreSQL is ready!"

# 2. Load schema (skip pg_cron and pg_net since they're Supabase-only)
echo ""
echo "📋 Loading schema..."
# Create a modified schema without pg_cron/pg_net extensions
docker exec -i $CONTAINER_NAME psql -U $DB_USER -d $DB_NAME -v ON_ERROR_STOP=0 <<'ENDSQL'
-- Enable pgcrypto only (pg_cron and pg_net are Supabase-specific)
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
ENDSQL

# Load schema (filter out pg_cron and pg_net lines)
cat supabase/schema.sql | \
  grep -v "pg_cron" | \
  grep -v "pg_net" | \
  docker exec -i $CONTAINER_NAME psql -U $DB_USER -d $DB_NAME -v ON_ERROR_STOP=0

echo "✅ Schema loaded!"

# 3. Load seed data
echo ""
echo "🌱 Seeding data (cages + rabbits)..."
docker exec -i $CONTAINER_NAME psql -U $DB_USER -d $DB_NAME < supabase/seed.sql
echo "✅ Seed data loaded!"

# 4. Load helper functions
echo ""
echo "🔧 Loading helper functions..."
docker exec -i $CONTAINER_NAME psql -U $DB_USER -d $DB_NAME < supabase/helpers.sql
echo "✅ Helper functions loaded!"

# 5. Load test samples
echo ""
echo "🧪 Loading test samples..."
docker exec -i $CONTAINER_NAME psql -U $DB_USER -d $DB_NAME < supabase/test_samples.sql
echo "✅ Test samples loaded!"

# 6. Run verification
echo ""
echo "🔍 Verification Results:"
echo "========================"
docker exec -i $CONTAINER_NAME psql -U $DB_USER -d $DB_NAME <<'ENDSQL'
SELECT '🏠 Cages:          ' || COUNT(*)::text FROM cage;
SELECT '🐇 Rabbits:         ' || COUNT(*)::text FROM rabbit;
SELECT '💰 Ledger entries:  ' || COUNT(*)::text FROM farm_ledger;
SELECT '🤝 Breeding sessions:' || COUNT(*)::text FROM breeding_session;
SELECT '🍼 Litters:         ' || COUNT(*)::text FROM litter;
SELECT '🔔 Notifications:   ' || COUNT(*)::text FROM notification;
SELECT '';
SELECT '📊 Monthly P&L:';
SELECT '   Month: ' || to_char(month, 'Mon YYYY') ||
       ' | Income: +' || total_income::text || ' EGP' ||
       ' | Expense: -' || total_expense::text || ' EGP' ||
       ' | Net: ' || net_profit::text || ' EGP'
FROM v_monthly_pnl;
SELECT '';
SELECT '🐇 Active Pregnancies:';
SELECT '   Mother ' || mother_tag || ' in Cage ' || cage_label ||
       ' | Due: ' || expected_delivery::text ||
       ' | Days left: ' || days_remaining::text
FROM v_active_pregnancies;
ENDSQL

echo ""
echo "==================================="
echo "✅ Local environment ready!"
echo ""
echo "To connect manually:"
echo "  psql postgresql://$DB_USER:$DB_PASS@localhost:$DB_PORT/$DB_NAME"
echo ""
echo "To run the bot simulator:"
echo "  python3 test/bot_simulator.py"
echo ""
echo "To stop:"
echo "  docker rm -f $CONTAINER_NAME"
