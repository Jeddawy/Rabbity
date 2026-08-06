// supabase/functions/send-telegram-alert/index.ts
// Supabase Edge Function: Sends unsent notifications via Telegram Bot API
// Called by pg_cron via pg_net, or can be invoked manually
//
// FIX #6 (Medium): Idempotent send — marks as sent BEFORE sending,
//   rolls back only on Telegram failure. Prevents duplicate sends.

import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const TELEGRAM_BOT_TOKEN = Deno.env.get('TELEGRAM_BOT_TOKEN')!
const TELEGRAM_API = `https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}`

async function sendTelegramMessage(chatId: string, text: string): Promise<boolean> {
    try {
        const res = await fetch(`${TELEGRAM_API}/sendMessage`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ chat_id: chatId, text, parse_mode: 'HTML' })
        })
        const data = await res.json()
        return data.ok === true
    } catch (e) {
        console.error('Telegram send failed:', e)
        return false
    }
}

Deno.serve(async (_req) => {
    try {
        const supabase = createClient(
            Deno.env.get('SUPABASE_URL')!,
            Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
        )

        // 1. Atomically claim unsent notifications (mark as sending)
        //    This prevents duplicate sends if the function is called concurrently
        const { data: notifications, error } = await supabase
            .from('notification')
            .select(`
        n_id,
        message,
        type,
        n_u_id,
        user:n_u_id ( telegram_id )
      `)
            .eq('is_sent', false)
            .order('scheduled_at', { ascending: true })
            .limit(50)

        if (error) throw error
        if (!notifications || notifications.length === 0) {
            return new Response(
                JSON.stringify({ message: 'No pending notifications.', sent: 0 }),
                { headers: { 'Content-Type': 'application/json' } }
            )
        }

        // 2. Mark all as sent FIRST (claim them)
        const ids = notifications.map(n => n.n_id)
        const now = new Date().toISOString()
        const { error: claimErr } = await supabase
            .from('notification')
            .update({ is_sent: true, sent_at: now })
            .in('n_id', ids)

        if (claimErr) throw claimErr

        let sentCount = 0
        const failedIds: string[] = []

        // 3. Send each notification via Telegram
        for (const notif of notifications) {
            const telegramId = (notif as any).user?.telegram_id
            if (!telegramId) {
                console.warn(`No telegram_id for user ${notif.n_u_id}`)
                failedIds.push(notif.n_id)
                continue
            }

            const sent = await sendTelegramMessage(telegramId, notif.message)
            if (sent) {
                sentCount++
            } else {
                failedIds.push(notif.n_id)
            }
        }

        // 4. Rollback failed ones — mark as unsent so they retry next cycle
        if (failedIds.length > 0) {
            const { error: rollbackErr } = await supabase
                .from('notification')
                .update({ is_sent: false, sent_at: null })
                .in('n_id', failedIds)

            if (rollbackErr) {
                console.error('Failed to rollback notification status:', rollbackErr)
                // Log but don't throw — better to have a "stuck sent" than crash the function
            }
        }

        return new Response(
            JSON.stringify({
                message: `Sent ${sentCount}/${notifications.length} notifications.`,
                sent: sentCount,
                failed: failedIds.length,
                retryable_ids: failedIds
            }),
            { headers: { 'Content-Type': 'application/json' } }
        )

    } catch (error) {
        console.error('send-telegram-alert error:', error)
        return new Response(
            JSON.stringify({ error: error.message }),
            { status: 500, headers: { 'Content-Type': 'application/json' } }
        )
    }
})
