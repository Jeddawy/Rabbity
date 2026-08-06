// supabase/functions/process-breeding/index.ts
// Supabase Edge Function: Handles mating, birth, and weaning events
// Called by n8n workflow when Gemini detects a breeding command
//
// FIXES APPLIED (v2):
//   ✅ #1 Critical: Deterministic unique offspring tag_id (mother-L{n}-K{n})
//   ✅ #3 High: Transaction-safe via database RPC functions
//   ✅ #4 High: Auth/ownership validation at entry point

import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const GESTATION_DAYS = 31
const WEANING_DAYS = 30

Deno.serve(async (req) => {
  try {
    // ---- Input validation ----
    const body = await req.json()
    const { farm_id, user_id, event_type, tag_id, count, dead_count, date } = body

    if (!farm_id || !user_id || !event_type || !tag_id) {
      return new Response(
        JSON.stringify({ error: 'Missing required fields: farm_id, user_id, event_type, tag_id' }),
        { status: 400, headers: { 'Content-Type': 'application/json' } }
      )
    }

    if (!['mating', 'birth', 'weaning'].includes(event_type)) {
      return new Response(
        JSON.stringify({ error: `Invalid event_type: "${event_type}". Must be: mating, birth, or weaning` }),
        { status: 400, headers: { 'Content-Type': 'application/json' } }
      )
    }

    // ---- Auth: verify user owns the farm ----
    const supabase = createClient(
      Deno.env.get('SUPABASE_URL')!,
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
    )

    const { data: farm, error: farmErr } = await supabase
      .from('farm')
      .select('f_id, f_u_id')
      .eq('f_id', farm_id)
      .single()

    if (farmErr || !farm) {
      return new Response(
        JSON.stringify({ error: 'Farm not found.' }),
        { status: 404, headers: { 'Content-Type': 'application/json' } }
      )
    }

    if (farm.f_u_id !== user_id) {
      return new Response(
        JSON.stringify({ error: 'Access denied: you do not own this farm.' }),
        { status: 403, headers: { 'Content-Type': 'application/json' } }
      )
    }

    // ---- Call the appropriate transaction-safe RPC function ----
    const event_date = date || new Date().toISOString().split('T')[0]

    if (event_type === 'mating') {
      const { data, error } = await supabase.rpc('fn_process_mating', {
        p_farm_id: farm_id,
        p_tag_id: tag_id,
        p_mating_date: event_date,
        p_gestation_days: GESTATION_DAYS
      })
      if (error) throw error
      return new Response(JSON.stringify(data), { headers: { 'Content-Type': 'application/json' } })
    }

    if (event_type === 'birth') {
      const { data, error } = await supabase.rpc('fn_process_birth', {
        p_farm_id: farm_id,
        p_tag_id: tag_id,
        p_delivery_date: event_date,
        p_born_alive: count || 0,
        p_born_dead: dead_count || 0,
        p_weaning_days: WEANING_DAYS
      })
      if (error) throw error
      return new Response(JSON.stringify(data), { headers: { 'Content-Type': 'application/json' } })
    }

    if (event_type === 'weaning') {
      const { data, error } = await supabase.rpc('fn_process_weaning', {
        p_farm_id: farm_id,
        p_user_id: user_id,
        p_tag_id: tag_id,
        p_weaning_date: event_date,
        p_weaned_count: count
      })
      if (error) throw error
      return new Response(JSON.stringify(data), { headers: { 'Content-Type': 'application/json' } })
    }

    return new Response(
      JSON.stringify({ error: `Unknown event type: ${event_type}` }),
      { status: 400, headers: { 'Content-Type': 'application/json' } }
    )

  } catch (error) {
    console.error('process-breeding error:', error)
    return new Response(
      JSON.stringify({ error: error.message || 'Internal server error' }),
      { status: 500, headers: { 'Content-Type': 'application/json' } }
    )
  }
})
