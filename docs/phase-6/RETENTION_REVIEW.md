# Approved retention policy

The exact proposed migration is [the applied-policy SQL](../../db/migrations/20261130033750_retention_policy.sql). The owner explicitly approved applying this recurring policy on November 29, 2026 (America/Chicago). Application and verification results are recorded in REPORT.md.

The automatic approval reviewer rejected applying a live recurring deletion policy because the owner had not explicitly approved irreversible deletion or the seven-day policy. This document makes that policy concrete for review.

- Every five minutes, remove up to 200 sessions that have expired (normal expiry is 24 hours) or are at least seven days old. Session deletion cascades to its messages, prompts, events, copied facts, proposals, challenge records and simulated action ledger.
- Remove up to 200 expired five-minute identity challenges and invalidate up to 200 expired pending proposals. Keep live-session committed proposals, receipts, operation IDs and replay events so duplicate confirmation can reconcile.
- Prune minute dispatch counters after one day and daily usage counters after seven days. Prune only this job's completed cron log records older than seven days, up to the batch limit.
- Use a private SECURITY INVOKER function with public execution revoked. Locked sessions are skipped and checked on later runs. The schedule runs in Supabase, independently of the sleeping web server. A paused database cannot execute its schedule.

Read-only preview on November 29, 2026 (America/Chicago): one session exists; zero sessions/messages/action-ledger rows are eligible. One expired identity challenge is eligible. Zero pending proposals are expired. The current conversation and refund receipt remain untouched until that session expires.

Deletion is permanent through the app. Approval authorizes applying this exact policy, its periodic future execution, and synthetic verification of its deletion behavior. No external support message, payment or paid service is involved.
