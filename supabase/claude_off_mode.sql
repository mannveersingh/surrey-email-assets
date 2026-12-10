-- ============================================================================================================
-- "CLAUDE IS OFF" MODE – GitHub sends every email at CLAUDE'S OWN TIME (not 45–60 min later as a backup)
--
-- Use when Mannveer's Claude usage limit is used up (first used 10 Dec 2026, limit resets Mon 14 Dec 2026).
-- Normal mode (supabase/email_triggers.sql) starts the GitHub backup 45–60 minutes after Claude, so it only fills
-- gaps. In this mode the first slot of each job moves to Claude's exact time. Everything else stays the same:
-- Sent-folder duplicate check, --window check, 2nd safety slot, level 3+ only as drafts to Mannveer.
-- Run in Supabase → SQL editor (project surrey-dashboard). All times UTC (IST = UTC+5:30, BC = UTC-7).
--
-- !! Do not leave this on once Claude works again: Claude and GitHub would start at the same minute and could
-- !! both send. PART C switches back automatically; change its date to the day the limit resets.
-- ============================================================================================================
-- STATUS 11 Dec 2026: Mannveer PAUSED his Claude.ai email tasks for good – GitHub is now the MAIN sender at
-- Claude's times. Part A stays ON. The automatic switch-back (Part C, job `email-claude-back-on`) was switched
-- OFF, not deleted:   select cron.alter_job((select jobid from cron.job where jobname = 'email-claude-back-on'), active := false);
-- If Mannveer ever turns the Claude.ai tasks back on: run PART B first (otherwise both send at the same minute).
-- ============================================================================================================

-- PART A – switch ON (GitHub at Claude's times)
select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-preview'),        schedule := '30 1 * * 1-6');   -- 7:00 AM IST
select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-india-staff-1'),  schedule := '0 4 * * 1-6');    -- 9:30 AM IST staff + Ratika/Karnal
select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-india-3pm'),      schedule := '30 9 * * 1-6');   -- 3:00 PM IST
select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-canada-staff-1'), schedule := '30 16 * * 1-6');  -- 9:30 AM PT staff + Jasmine
select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-canada-3pm'),     schedule := '0 22 * * 1-6');   -- 3:00 PM PT
select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-boss-1'),         schedule := '0 1 * * 0,2-6');  -- 6:00 PM PT (Mon–Sat PT)

-- PART B – switch OFF (back to normal backup times, same as email_triggers.sql)
-- select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-preview'),        schedule := '15 2 * * 1-6');
-- select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-india-staff-1'),  schedule := '0 5 * * 1-6');
-- select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-india-3pm'),      schedule := '15 10 * * 1-6');
-- select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-canada-staff-1'), schedule := '30 17 * * 1-6');
-- select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-canada-3pm'),     schedule := '0 23 * * 1-6');
-- select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-boss-1'),         schedule := '30 2 * * 0,2-6');

-- PART C – switch OFF automatically on the reset day (here: Mon 14 Dec 2026 00:00 UTC = 5:30 AM IST), then the
-- job removes itself. Change '0 0 14 12 *' to the reset day if used again.
select cron.schedule('email-claude-back-on', '0 0 14 12 *', $job$
  select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-preview'),        schedule := '15 2 * * 1-6');
  select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-india-staff-1'),  schedule := '0 5 * * 1-6');
  select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-india-3pm'),      schedule := '15 10 * * 1-6');
  select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-canada-staff-1'), schedule := '30 17 * * 1-6');
  select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-canada-3pm'),     schedule := '0 23 * * 1-6');
  select cron.alter_job((select jobid from cron.job where jobname = 'email-backup-boss-1'),         schedule := '30 2 * * 0,2-6');
  select cron.unschedule('email-claude-back-on');
$job$);

-- CHECK: select jobname, schedule, active from cron.job where jobname like 'email-%' order by jobname;
