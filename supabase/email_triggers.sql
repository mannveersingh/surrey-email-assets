-- ============================================================================================================
-- ON-TIME TRIGGERS for the GitHub email workflows (run once in Supabase → SQL editor, project surrey-dashboard)
--
-- WHY: GitHub's own `schedule` starts runs hours late (seen Dec 2026: 7–13 hours), so the backup emails were
-- always skipped. Supabase pg_cron is exact (it already runs zoho-sync every 10 min), so it starts the GitHub
-- workflows through the GitHub API (workflow_dispatch) at the right minute. GitHub then starts the job within
-- seconds. GitHub's own schedule stays as a fallback; a duplicate run never sends twice (Sent folder + sent log).
--
-- NEEDS ONE SECRET (never in this repo): a GitHub fine-grained token
--   github.com → Settings → Developer settings → Fine-grained tokens → Generate new token
--   Repository access: Only select repositories → mannveersingh/surrey-email-assets
--   Permissions → Repository → Actions: Read and write.   Expiry: 1 year (put a reminder in the calendar).
-- Save it in the private table app_secrets (run this line alone, with the real token, in the SQL editor):
--   insert into app_secrets(name, value) values ('github_dispatch_token', 'github_pat_...')
--   on conflict (name) do update set value = excluded.value;
--
-- CHECK IT WORKS:  select * from email_trigger_status;          (last 20 calls, HTTP 204 = OK)
-- TURN OFF:        select cron.unschedule(jobname) from cron.job where jobname like 'email-%';
-- All times are UTC (IST = UTC+5:30, BC = UTC-7 all year). Same times as the workflow files.
-- ============================================================================================================

create extension if not exists pg_cron;
create extension if not exists pg_net;

create or replace function public.dispatch_email_workflow(workflow text, inputs jsonb)
returns bigint
language sql
security definer
set search_path = public, extensions
as $$
  select net.http_post(
    url     := 'https://api.github.com/repos/mannveersingh/surrey-email-assets/actions/workflows/' || workflow || '/dispatches',
    headers := jsonb_build_object(
                 'Authorization', 'Bearer ' || (select value from public.app_secrets where name = 'github_dispatch_token'),
                 'Accept', 'application/vnd.github+json',
                 'X-GitHub-Api-Version', '2022-11-28',
                 'User-Agent', 'surrey-pg-cron',
                 'Content-Type', 'application/json'),
    body    := jsonb_build_object('ref', 'main', 'inputs', inputs),
    timeout_milliseconds := 20000);
$$;
revoke all on function public.dispatch_email_workflow(text, jsonb) from public, anon, authenticated;

-- Backup sender (sends only what Claude did not send)
select cron.schedule('email-backup-preview',        '15 2 * * 1-6',   $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"preview"}')$$);
select cron.schedule('email-backup-india-staff-1',  '0 5 * * 1-6',    $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"india-staff"}')$$);
select cron.schedule('email-backup-india-staff-2',  '0 6 * * 1-6',    $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"india-staff"}')$$);
select cron.schedule('email-backup-india-3pm',      '15 10 * * 1-6',  $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"india-3pm"}')$$);
select cron.schedule('email-backup-canada-staff-1', '30 17 * * 1-6',  $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"canada-staff"}')$$);
select cron.schedule('email-backup-canada-staff-2', '30 18 * * 1-6',  $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"canada-staff"}')$$);
select cron.schedule('email-backup-canada-3pm',     '0 23 * * 1-6',   $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"canada-3pm"}')$$);
select cron.schedule('email-backup-boss-1',         '30 2 * * 0,2-6', $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"boss"}')$$);
select cron.schedule('email-backup-boss-2',         '30 3 * * 0,2-6', $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"boss"}')$$);

-- India filing department (13 Dec 2026): 10:00 AM IST report + 4:00 PM IST reminder (AGENTS.md §4b)
select cron.schedule('email-backup-filing',         '30 4 * * 1-6',   $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"filing"}')$$);
select cron.schedule('email-backup-filing-4pm',     '30 10 * * 1-6',  $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"filing-4pm"}')$$);
select cron.schedule('email-backup-filing-evening', '45 11 * * 1-6',  $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"filing-evening"}')$$);   -- 5:15 PM IST, Charan, CC Ratika

-- Marketing team daily lead report (17 Dec 2026): 9:31 AM IST, queues behind the 9:30 India staff run
select cron.schedule('email-backup-marketing',      '1 4 * * 1-6',    $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"marketing"}')$$);
select cron.schedule('email-backup-marketing-data', '1 4 * * 0',      $$select public.dispatch_email_workflow('backup-emails.yml', '{"job":"marketing-data"}')$$);  -- Sunday: save Saturday's data for the dashboard, no email

-- Daily copy of every email to Mannveer (to forward)
select cron.schedule('email-copy-india-staff',  '5 4 * * 1-6',    $$select public.dispatch_email_workflow('copy-to-mannveer.yml', '{"what":"india-staff","timed":"true"}')$$);
select cron.schedule('email-copy-india-3pm',    '35 9 * * 1-6',   $$select public.dispatch_email_workflow('copy-to-mannveer.yml', '{"what":"india-3pm","timed":"true"}')$$);
select cron.schedule('email-copy-canada-staff', '35 16 * * 1-6',  $$select public.dispatch_email_workflow('copy-to-mannveer.yml', '{"what":"canada-staff","timed":"true"}')$$);
select cron.schedule('email-copy-canada-3pm',   '5 22 * * 1-6',   $$select public.dispatch_email_workflow('copy-to-mannveer.yml', '{"what":"canada-3pm","timed":"true"}')$$);
select cron.schedule('email-copy-boss',         '5 1 * * 0,2-6',  $$select public.dispatch_email_workflow('copy-to-mannveer.yml', '{"what":"boss","timed":"true"}')$$);

-- Self-heal watchdog (11 Dec 2026): every hour – starts missed send slots, keeps workflows switched on (AGENTS.md §3d)
select cron.schedule('email-watchdog',          '20 * * * *',     $$select public.dispatch_email_workflow('self-heal.yml', '{"mode":"watchdog"}')$$);
-- Health view: did GitHub accept the calls? GitHub answers 204 (= started) with an empty body;
-- 401 = token wrong/expired, 404/403 = token has no Actions access. (The view also shows the zoho-sync calls.)
create or replace view public.email_trigger_status as
select r.id, r.created, r.status_code, left(coalesce(r.content::text, r.error_msg, ''), 200) as detail
from net._http_response r
where r.created > now() - interval '3 days'
order by r.id desc
limit 20;
revoke all on public.email_trigger_status from anon, authenticated;
