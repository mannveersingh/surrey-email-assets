# AGENTS.md – read this first (for any AI or developer)

This repo is the **daily Zoho CRM email system** of Surrey Immigration Consultancy
(offices: Ludhiana and Karnal in India, Surrey BC in Canada). Owner: **Mannveer Singh,
CRM Administration** (mannveer@surreyic.com). This file explains every moving part,
where it lives, and the rules you must never break.
**Past chats, Mannveer's decisions and how he likes to work: [docs/HISTORY.md](docs/HISTORY.md)** – read it next, and
add a section to it at the end of every session.

---

## 1. Hard rules (never break)

1. **Zoho CRM, Zoho People and Zoho Sign are READ-ONLY.** Never create, update or delete records.
2. **Never delete anything** (Zoho, Supabase rows, repo history, scheduled tasks). Ask Mannveer first.
3. **Mail is sent only from mannveer@surreyic.com** (Zoho Mail account `4729951000000002002`).
4. **Tests go only to mannveer@surreyic.com.** Never test on staff.
5. **No secrets in this repo** – it is public. Keys live in GitHub Secrets and the private Supabase table `app_secrets`.
6. **No private staff data in this repo** (warning levels, birthdays, sent emails). They live in Supabase `worker_state`.
7. Before writing anything anywhere, tell Mannveer what will be written and what it changes, in simple words.
8. Warning level 3+ is never sent automatically. Termination letters are drafts only. Only exceptions, each approved by Mannveer himself:
   a Warning 3 from a missed target whose end date is in `settings.yaml warning3_approved`, and a termination letter for the exact
   `<user id>:<deadline>` in the private GitHub secret `TERMINATION_APPROVED` (runbook 12.9).
9. Every number in an email must come from a live query in that run.

---

## 2. The whole system on one page

```
                    ┌──────────────── Zoho (India DC, read-only) ───────────────┐
                    │ CRM (leads, calls, notes, tasks, deals)  People (attendance│
                    │ + employee form: birthdays)  Sign (agreements)  Mail (send)│
                    └──────┬──────────────────────┬───────────────────────┬──────┘
                           │                      │                       │
  ① Claude.ai scheduled tasks (PAUSED 11 Dec) ② GitHub Actions (MAIN sender) ③ Supabase project
     read the runbook + templates from the       • Backup emails  (send only     "surrey-dashboard"
     Claude project, query Zoho by MCP,            what Claude missed)          • pg_cron every 10 min →
     send real emails to staff                   • Daily copy to Mannveer         edge fn zoho-sync copies
                                                   (everything, to forward)       Zoho → tables + Sent folder
                                                                                 • worker_state (warnings…)
                                                                                 • app_secrets (Zoho keys)
                                                                                        │
                                                        ④ Dashboard s-dashboard-ecru.vercel.app
                                                           repo mannveersingh/S-dashboard (reads Supabase)
```

| Part | Where | What it does |
|---|---|---|
| Claude.ai scheduled tasks | claude.ai, project "Surrey Immigration user Daily activity" | **PAUSED by Mannveer since 11 Dec 2026** – GitHub Actions is now the main sender at the same times (section 3b) |
| Runbook (the rules) | `docs/RUNBOOK.md` (same text as project doc `claude/surrey-daily-email-runbook.md`) | Source of truth for every rule |
| Email templates | `worker/src/email_engine.py`, `worker/src/email_engine_extra.py` (same as project docs `claude/surrey-email-engine*.py`) | HTML of every email |
| Backup sender | `.github/workflows/backup-emails.yml` + `worker/src/run.py` | Sends only emails missing from the Zoho Mail Sent folder |
| On-time trigger | `supabase/email_triggers.sql` (Supabase pg_cron → GitHub API) | Starts both workflows at the exact minute (GitHub's own cron is hours late) |
| Daily copy | `.github/workflows/copy-to-mannveer.yml` + `run.py --copy` | Sends every email only to Mannveer with “[COPY]” and a forward-to box |
| **Targets** | **Dashboard → Targets tab** (Supabase `targets` + `branches.monthly_target`), read by `worker/src/targets.py` | Personal monthly, deadline (with date) and branch targets – Mannveer edits them there, never in code |
| Settings | `worker/config/settings.yaml` | Offices, roles, branches, CC, holidays, grace (targets here = emergency fallback only) |
| Shared state | Supabase table `worker_state` | `strike_log.json`, `three_pm_log.json`, `sent_log.json`, `staff_dates.json` |
| Dashboard | repo `mannveersingh/S-dashboard`, Vercel | Staff performance website + “Emails” tab + **Targets** tab; sign-in with Zoho / email code / password (its AGENTS.md) |
| Team questionnaire | `Questionnaire/` (own Vercel project, folder uploaded by hand with Vercel Drop, not from GitHub) | One-page daily report with spoken questions; each person sends it from **their own** Zoho Mail to Mannveer. Separate from the email jobs. See its README |
| AI-written text | `worker/src/writer.py` + secret `KIRO_API_KEY` | Kiro writes intro / done / not-correct / tips / sign-off in Mannveer's voice; every number checked, else fixed text |

---

## 3. Email schedule (Mon–Sat; Sundays and office holidays skipped)

| Email | To | Claude.ai task (main) | GitHub backup (only if missing) | GitHub copy to Mannveer |
|---|---|---|---|---|
| Warning preview | Mannveer | 7:00 AM IST | 7:45 AM IST | – |
| Staff daily reports – India | each Counselor/OTC (CC Ratika for Ludhiana) | 9:30 AM IST | 10:30 & 11:30 AM IST | 9:35 AM IST |
| Branch reports – Ludhiana (Ratika), Karnal (Amanpreet) | CC Boota Sir + Gurjot Sir | 9:30 AM IST run | same | same |
| 3 PM pending reminder – India | each staff | 3:00 PM IST | 3:45 PM IST | 3:05 PM IST |
| Staff daily reports – Canada | Manager / Sales Canada Team + Sales and Filings Coordinator (no CC) | 9:30 AM PT | 10:30 & 11:30 AM PT | 9:35 AM PT |
| Branch report – Surrey Canada (Jasmine) | CC Boota Sir + Gurjot Sir | 9:30 AM PT run | same | same |
| 3 PM pending reminder – Canada | each staff | 3:00 PM PT | 4:00 PM PT | 3:05 PM PT |
| Boss report | bsidhu@surreyic.com, gsidhu@surreyic.ca | 6:00 PM PT | 7:30 & 8:30 PM PT | 6:05 PM PT |
| **Filing daily report – India** (§4b) | each filing officer, CC charan@surreyic.ca + ratika@surreyic.ca | – (GitHub only) | 10:00 AM IST (`job=filing`) | – |
| **Filing 4 PM reminder – India** (§4b) | each filing officer, CC charan@surreyic.ca + ratika@surreyic.ca | – (GitHub only) | 4:00 PM IST (`job=filing-4pm`) | – |
| **Filing Team Report – Charnjeet Kaur (filing head)** (§4b) | charan@surreyic.ca, CC ratika@surreyic.ca | – | 10:00 AM IST (same `filing` run) | – |
| **Filing Evening Summary (WhatsApp format)** (§4b) | charan@surreyic.ca, CC ratika@surreyic.ca | – | 5:15 PM IST (`job=filing-evening`) | – |
| **Daily Sales Team Lead Report – Marketing** (§4c) | reema@surreyic.ca, rakesh@surreyic.ca (no CC) | – | 9:31 AM IST (`job=marketing`) | – |

Claude.ai task IDs: India 9:30 `trig_01HbcbTNbaHUjJXHrJQCUXMT` · Canada 9:30 `trig_01SnPriXuiu5cMZ12dUm85T8` ·
India 3 PM `trig_01TBfgXqeYbfzTWFqaS5D74u` · Canada 3 PM `trig_01GpdnEqUGuA6vNkg1MuC341` · Boss `trig_013LSrkGx7rNbYvb1RS7wiDA` ·
7 AM preview `trig_016cWrr1nVKt1X8AKL32RDTg`. **Since 11 Dec 2026 Mannveer has PAUSED these tasks himself** ("send from
GitHub Actions in its time"). GitHub Actions is the **main sender** and sends every email at the times in the "Claude.ai task"
column (pg_cron first slot); the later slots are its own safety re-checks. Do not turn the Claude tasks back on without
Mannveer – if he does, run PART B of `supabase/claude_off_mode.sql` first.

GitHub cron is UTC. IST = UTC+5:30. BC = UTC-7 all year (tzdata: BC on permanent daylight time).

### 3b. How the GitHub workflows start (IMPORTANT)
GitHub's own `schedule:` is **not reliable**: in Dec 2026 runs started **7–13 hours late**, so every backup run was
skipped ("outside local window") and nothing was ever sent. Fix (10 Dec 2026):
1. **Supabase pg_cron** (project surrey-dashboard) calls the GitHub API `workflow_dispatch` at the exact times
   (backup: input `job`, copy: inputs `what` + `timed=true`). File: `supabase/email_triggers.sql`.
   Needs the secret `github_dispatch_token` in Supabase `app_secrets` (fine-grained token, this repo only,
   Actions: read & write, expires after 1 year → renew it).
2. GitHub's `schedule:` stays as a fallback. Every job has a `--window` (local hours). A run that starts late
   sends nothing and shows a **yellow warning** "Started late – outside local window".
3. Duplicate starts are harmless: the backup checks the Zoho Mail Sent folder + `sent_log.json`; copies are sent once per day.

**Claude usage used up? → "Claude-off mode"** (`supabase/claude_off_mode.sql`). Part A moves the first slot of each
backup job to **Claude's own time** (7:00 / 9:30 / 3:00 PM IST, 9:30 AM / 3:00 PM / 6:00 PM PT), so staff get their
emails on time with no Claude at all. **ON since 10 Dec 2026 and now PERMANENT (11 Dec 2026)** – Mannveer paused the
Claude.ai tasks, so GitHub is the main sender. The automatic switch-back job `email-claude-back-on` is **inactive**
(`active = false`, kept, not deleted). Only if the Claude tasks are switched on again: run PART B, otherwise both start
at the same minute.

**Live or test?** Repo variable `TEST_MODE` (Settings → Secrets and variables → Actions → Variables).
Missing or `1` = backup emails go ONLY to mannveer@surreyic.com with "[TEST]". `0` = real staff / managers / bosses.
Only Mannveer decides this.

### 3d. Self-heal and watchdog (no human work – Mannveer, 11 Dec 2026)
Workflow `.github/workflows/self-heal.yml` + `worker/tools/heal.py`:
- **Heal** – starts by itself when a *Backup emails* or *Daily copy* run on `main` fails. Temporary problem (network, Zoho,
  GitHub) → waits 3 min and starts the same job again. Python error in `worker/src` → Kiro proposes a small fix as exact
  text replacements → safety rules (only `worker/src/*.py` except state.py, max 3 edits / 40 lines, never touches test
  mode, recipients, sending, Sent-folder / sent-log checks, --dry/--copy/--window, warning levels, grace, pauses, state
  or Supabase/Zoho writes; never adds shell, eval, env reads, URLs, deletes or silent `pass`) → compile + previews +
  **live dry run** of the failed job → only then pushed to main ("Self-heal: …" commit) and the job is started again.
  Login/token errors → email to Mannveer (cannot be healed). Every heal emails a short report ONLY to Mannveer.
  Limits per day: 2 re-runs per job, 1 fix try per error, 3 fixes (`worker_state` → `heal_log.json`).
- **Watchdog** – hourly from Supabase pg_cron (`email-watchdog`, `20 * * * *`; GitHub schedule every 3 h as fallback):
  a send slot (preview 7:00, India 9:30 / 3 PM IST, Canada 9:30 / 3 PM PT, boss 6 PM PT) passed 40+ minutes ago, its
  window is still open and there is no successful run → it starts the job (max 2 per job per day). It also re-enables
  all three workflows every hour (GitHub switches off workflows after 60 days without commits) and emails Mannveer once a
  day if Supabase gets 401/403/404 from GitHub (token expired).
- Every workflow run now has a name = its job (`run-name`), e.g. `india-staff`, `schedule 0 5 * * 1-6`, `copy boss timed=true`.
- Kiro never gets a secret: the fix step has only `KIRO_API_KEY`, checkout has no git token, and nothing it writes is printed.

### 3c. Is the backup really working? (a green tick is NOT proof)
- Actions → *Backup emails* → open a run → step "Send missing emails". Lines mean:
  `SENT:` sent now · `Claude already sent it today, skip` = fine, Claude did it · `::warning::Started late` = this
  run came too late and sent nothing · `DRY:` test build only.
- Supabase: `select * from email_trigger_status;` → 204 = GitHub accepted the on-time start; 401 = token expired.
- Supabase: `select jobname, schedule, active from cron.job where jobname like 'email-%';` → 16 jobs (incl. `email-watchdog`; `email-claude-back-on` inactive).
- Actions → *Self-heal and watchdog*: `heal …` runs = a failed job was handled (report in Mannveer's inbox); `watchdog` runs say `Watchdog done – N job(s) started`.
- Every email sent by the backup is also saved in Supabase `email_log` and visible in the dashboard "Emails" tab.

---

## 4. What each staff email contains

KPI cards · warning status (ladder) · 🕘 attendance (check-in / check-out / hours; if one is missing and not a half day,
staff must reply with the reason) · 💬 **Retainment check** when 0 retained (“you had X leads assigned and Y created,
made Z calls, but no client was retained” + 3 questions) · 🎯 monthly target card + **✍️ Note from Mannveer**
(how many more, per-day pace, 3 actions) · 📊 last 6 working days: leads you got vs clients retained (bars + table) ·
call-these-3-first · time across Zoho apps (CRM + Sign) · pending leads (15 listed, full count shown) · overdue items ·
birthday / work-anniversary / festival banner · personal sign-off.
Samples of every email: `templates/previews/*.html`, screenshots in `templates/screenshots/`.

### Targets come from the dashboard (since 10 Dec 2026)
Mannveer sets every target in **https://s-dashboard-ecru.vercel.app/targets**; nothing is typed in code any more.
`worker/src/targets.py` loads them at the start of every run (log line `Targets: N rows from the dashboard Targets tab`):
- **Personal monthly target** (`targets.kind='monthly'`): from a month until changed. People without one get
  (branch target − personal targets in that branch) ÷ other counselors, rounded up (OTC without one: no target).
  → 🎯 monthly target card + Note from Mannveer in the staff email, branch-manager and boss reports.
- **Deadline target** (`targets.kind='deadline'`, start date + deadline date): shown at the top of the person's 9:30 email
  from the email sent on the start date until the deadline itself, with "If this target is not achieved by <date>,
  management will take action or issue a warning." The branch report lists everyone's progress; the boss report on the
  first working day after the deadline lists who missed it (runbook 12.6). Several deadlines can exist; the earliest
  running one is shown.
- **Branch monthly target** (`branches.monthly_target`): Ludhiana, Karnal, Surrey Canada.
- Retained = deals `Initial_Payment_Confirmation='Yes'`, counted on `Date_Confirmation`, by `Counselor_Owner`.
If Supabase cannot be reached the run uses the old values in `settings.yaml` (`personal_targets`, `deadline_target`,
`branch_managers.*.target`) and prints a yellow warning – they are a fallback only, do not edit them for real changes.
Values on 10 Dec 2026: monthly Alisha, Gurbakshish, Simranjeet Thandi, Manisha 45 · Palak (OTC) 25 · Simranjeet Gill 21 ·
Payal 20 · Indresh, Nisha 10; deadline 1–10 Dec: Alisha, Manisha, Gurbakshish, Simranjeet Thandi, Shivani 17 · Palak,
Simranjeet Gill 7 · Indresh, Payal 5; branches Ludhiana 300, Karnal 50, Surrey Canada 200.

---

## 4b. India FILING department emails (since 13 Dec 2026 – `worker/src/filing.py`, template `filing_engine.py`)
Asked by Mannveer 13 Dec 2026. Officers = `settings.yaml → filing.members` (Bavneet, Charu, Lovepreet, Nisha Kajal, Priya,
Vaishali); CC `filing.cc` (Charan). **`filing.live: false` = every filing email goes ONLY to Mannveer as [TEST]** (banner shows
the real To/CC), even when TEST_MODE=0. Mannveer switches to `true` himself when he is happy.
- `run.py filing` (10:00 AM IST, report day = yesterday) and `run.py filing4pm` (4:00 PM IST, today so far). pg_cron jobs
  `email-backup-filing` (`30 4 * * 1-6`) and `email-backup-filing-4pm` (`30 10 * * 1-6`). Dedupe keys `filing:` / `filing4pm:`.
- **Collected** = SUM `Second_Payment2` on Deals with **Owner = officer**, `Second_Payment_Confermation='Yes'`, counted on
  `Second_Payment_Date_Confirmation`. Indian Rupee (or empty currency) only; other currencies are listed, not added.
  Instalments (`SP_2/3/4_Inst`) are NOT counted (open question to Mannveer).
- **Targets are per PERIOD** (Mannveer 13 Dec: **11–20 Dec 2026 = ₹5,28,000, ₹66,000 per working day**), set in dashboard tab
  **Filing targets** (Supabase `filing_targets`: start_date, end_date, period_target, daily_target; migrations 0007+0008).
  Personal row beats the team default (`staff_id` null). Period pending ÷ working days left (Mon–Sat minus India holidays)
  = needed per day. No running period → only the daily fallback ₹66,000, no period card.
- Daily ≥ target → green 🏆 "Well done"; below → red **SERIOUS MISS** (saved in `worker_state` → `filing_log.json` on live
  sends only, for future warnings – no warning level is changed).
- **Where to collect**: open deals at `filing.collect_from_stages` with second payment not confirmed – deal link, client phone
  (`Contact_Name.Phone`, tel: link), group code, amount.
- **24-hour rule**: deal still in `filing.before_document_request` stages more than 24 h after it was assigned = serious miss.
  Assigned time = newest Owner change or Stage→Caseworker Assigned in the Zoho Timeline API (`zoho.timeline`), else Created_Time.
- Public logs print only counts (no amounts, names or phones).
- Mannveer 13 Dec (night): **due = `NOC_Balance`** (> 0 only) · **Hold deals are never counted or listed**
  (`filing.never_count_stages`) · CC **Charan + Ratika** · email goes to **every** officer, also without check-in
  (strict "check-in/out is compulsory" box, encouraging tone) · 🧭 plan = fewest clients whose NOC balance covers today's need
  (10 AM: max(daily target, month pace); 4 PM: what is left today) · 📝 deals with empty Group code / NOC balance / currency /
  phone · ⏱ time across Zoho apps: CRM measured from saved work (deal & contact updates, notes, calls, tasks); **Forms and
  WorkDrive show "Being connected"** until the Zoho Self Client token gets WorkDrive + Forms read scopes (Mannveer to add).
  Every table is max 3 columns so it fits a 360 px phone with the desktop layout.
- Mannveer 14 Dec: **4 PM email has no attendance**; it shows "⛔ Serious misses still open after this reminder – clear them or it
  is a WARNING in tomorrow's 10 AM report". 4 PM miss ids are logged (live sends only) in `filing_log.json → <day> → _4pm`;
  the next 10 AM email marks those still open as **WARNING** (`warnings` in the log; no automatic level ladder yet).
- **Filing head = Charnjeet Kaur** (`filing.head`, `head_name`, CC `head_cc` = Ludhiana BM Ratika) – `worker/src/filing_head.py`:
  10 AM team report (scoreboard incl. check-in/out, warnings, who needs extra effort, **retained Ludhiana/Karnal deals with
  no caseworker** = `Office_Location` + `Retained='Yes'` + stage before Caseworker Assigned, issues + solutions) and the
  **5:15 PM WhatsApp summary** (5:50 PM until 1 Jan 2027; CC `evening_cc` = Ratika) (`run.py filingevening`, pg_cron `email-backup-filing-evening` `45 11 * * 1-6`): exact boss
  format "Good Evening, Sir / Today Received Payment / Total Submitted File / <Name> Payment – / File –" (order Lovepreet,
  Charu, Nisha, Priya, Bavneet, Vaishali). Files = Stage changed to "File Submitted." that day (Zoho timeline).
- Phone: filing emails pass `filing_engine._fit()` (smaller side padding + KPI font) and fit 360 px in all 6 weekly looks
- Phone (14 Dec): every email goes through `email_engine.phone_safe()` (inside `shell()`): wide data tables (`class="tbl…"`)
  scroll sideways inside the email (`width:0;min-width:100%` wrapper). All 28 templates fit 360/390 px with or without
  @media; desktop stays pixel-identical. Check: render templates/previews/**/*.html at 360 px – scrollWidth must be 360.
- **LIVE since 14 Dec 2026 00:55** (`filing.live: true`, Mannveer). [TEST] sends are stored as `test:<key>` in sent_log so they
  never block a real send. Head email subject: "Filing Head Daily Report – Team Performance & Actions – <date>".
  Caseworker list = Office_Location Ludhiana/Karnal only (Canada never listed).

## 4d. Dashboard "Send an email" (2 Jan 2027, Mannveer)
Dashboard → Emails → **Send an email**: every template with "Send to me" / "Send to team" (or one person), any time, fresh Zoho data.
Flow: `/api/send-email` (S-dashboard; only mannveer@surreyic.com may send) → private row `worker_state` `send_now:<id>` → workflow
`send-now.yml` → `worker/src/send_now.py` → progress written back to the same row. The public log shows only "dashboard send".
- It **never** saves warning levels, 3 PM log, filing log or sent log, and never blocks the daily email (subject ends with
  " – Updated 5:20 PM"; `run.MANUAL_RE` ignores those in the Sent-folder check). `send()` returns `resent`, never `sent` – keep it that way.
- Level 3+ still only goes to Mannveer as a draft. Result-day and termination emails cannot be sent from here.
- New template = add it in `send_now.TEMPLATES` **and** S-dashboard `apps/web/lib/emailTemplates.ts` (same key).
- A request is used once and expires after 30 minutes. No `concurrency` group in send-now.yml on purpose (it could cancel a waiting daily run).

## 4c. MARKETING team daily lead report (since 17 Dec 2026 – `worker/src/marketing.py`, template `marketing_engine.py`)
To Reema + Rakesh (Marketing Department), no CC (Boota removed 17 Dec) (`settings.yaml → marketing`). **LIVE since 17 Dec 2026** (`marketing.live: true`; false = TEST, Mannveer only). Sunday job `marketing-data` (pg_cron `email-backup-marketing-data` `1 4 * * 0`) saves Saturday's data for the dashboard, no email. History: manual run with `day=2026-11-01:2026-12-15` + dry → builds/saves every day, never emails. "Leads with team" = new leads of the day now owned by the team. Section "Suggested for the best leads": top 3 per branch, 5+ calls, ≥50% with a proper note (20+ chars, call or lead note same day), no warning; score 40% notes + 40% ROI + 20% calls.
Job `marketing` (pg_cron `email-backup-marketing` `1 4 * * 1-6` = 9:31 AM IST; queues behind the 9:30 India staff run),
watchdog slot 09:31, dedupe key `marketing:<day>`. Report day = yesterday (India day). Team = Counselor + OTC (India,
branches Ludhiana/Karnal) and Manager / Sales Canada Team / Sales and Filings Coordinator (Surrey). Sections: KPIs (created, assigned, COLD, retained
paid, new leads untouched on Reema/Rakesh/Boota/Mannveer) · by office · branch tables Ludhiana → Karnal → Surrey (created
yesterday, cold yesterday, leads owned this month, created this month, retained this month, ROI = retained ÷ created ×100,
rank) · every lead made COLD yesterday (who, when, office, lead, phone, last note). COLD = Lead_Type → "Cold" read from the
lead's Zoho history (`done_by`); workflow "Cold Lead transfer to Reema" then moves the owner to Reema. The whole report is
also saved in Supabase `marketing_daily` (dashboard tab **Marketing**).

## 5. Definitions (must match the runbook)

| Number | Rule |
|---|---|
| Calls made | Calls `Owner` = user, `Call_Start_Time` in the day, has `Call_Duration`, not `Missed`, not `Cancelled` |
| Calls scheduled | created by user that day, start later than creation, no duration |
| Notes | Notes `Created_By` = user, `Created_Time` in the day |
| Leads assigned | Leads `Owner` = user, `Created_Time` in the day |
| Retained | Deals `Initial_Payment_Confirmation` = 'Yes' and `Date_Confirmation` = that day, credited to `Counselor_Owner` |
| Serious miss (strike) | only an item from that day’s 3 PM reminder still not cleared at 23:59 (runbook 4b) |

Retained numbers can rise after a report runs: staff often mark “payment Yes” with a back-dated Date_Confirmation later.

---

## 6. Gotchas learned the hard way

- **COQL accepts only 2 conditions per bracket**: `(a and b and c)` fails with SYNTAX_ERROR. Use `((a and b) and c)`.
  `worker/src/zoho.py → nest_where()` does this automatically for every query.
- Zoho Mail `sentDateInGMT` is IST mislabeled as GMT – use `receivedTime`.
- Supabase new keys (`sb_secret_…`) go only in the `apikey` header (no `Authorization: Bearer`). Code handles both.
- The Sent-folder duplicate check ignores subjects starting with `[COPY]` or `[TEST]`.
- Email bodies over ~60 KB are rejected by Zoho Mail; keep under ~45 KB (pending list capped at 15).
- GitHub Actions logs of a public repo are public: the code prints only record IDs, never email bodies.
- GitHub minutes are free because the repo is public.
- **GitHub `schedule:` runs can start hours late or not at all** (also in S-dashboard: its hourly sync ran ~2×/day).
  Never rely on it for timing – use the Supabase pg_cron trigger (section 3b).
- The backup must never raise a warning level twice for the same report day: `rules.decide()` checks
  `last_judged` / `last_strike`, and `run_staff` saves a level only for people whose email the backup itself sent.
- In TEST mode the backup never changes warning levels or the 3 PM log (staff did not get those emails).
- Zoho's normal Leads query **hides converted leads**. "Leads assigned / created" and the 6-day chart add them back
  (`data.converted_leads`), otherwise a lead assigned and converted the same day is not counted.
- "Overdue" = due **before today** (local). Tasks due today or later are not overdue.
- Deals field for "Initial Payment Request" is `Initial_Payment_Request` (boolean). Accounts set `Initial_Payment_Confirmation`
  (Yes / No / Not Clear) and `Reason_of_loss` (e.g. "Payment Not Received"). Only 'Yes' counts as retained.
- Staff emails are ~45–52 KB; Zoho rejects ~60 KB. `run_staff` shrinks the lists (and as a last resort drops the
  6-day chart) when an email is too big.

---

## 7. How to test safely

1. Offline: `cd worker && python src/run.py staff --office india --dry` (needs `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY`).
   Or on GitHub with no secrets on your machine: Actions → *Backup emails* → Run workflow → leave `job` empty,
   pick mode/office, `dry` = true. It reads live Zoho, builds every email, sends nothing, saves nothing.
2. Copy to Mannveer only: Actions → *Daily copy of all emails to Mannveer* → Run workflow → `what` = india-staff.
3. Rebuild template samples: `python worker/tools/build_previews.py`.
4. Check a number against Zoho with a COQL query before trusting a change.

## 8. Secrets and settings (names only)

GitHub repo secret `SUPABASE_SERVICE_ROLE_KEY` (Supabase secret key) · optional `ZOHO_CLIENT_ID`, `ZOHO_CLIENT_SECRET`,
`ZOHO_REFRESH_TOKEN` · repo variable `TEST_MODE` (missing/1 = backup sends only to Mannveer, 0 = live).
Optional secret `KIRO_API_KEY` (Kiro → account settings → API key): when set, both workflows install Kiro CLI and it
writes the personal intro / done / not-correct / tips / sign-off in Mannveer's voice (`worker/src/writer.py`). Every
number it writes is checked against that person's facts; anything else, or no key, = the fixed text.
Supabase `app_secrets`: zoho_client_id, zoho_client_secret, zoho_refresh_token, zoho_access_token, sync_key,
github_dispatch_token (on-time trigger, section 3b).
Zoho Self Client (api-console.zoho.in) scopes: ZohoCRM.coql.READ, ZohoCRM.modules.READ, ZohoCRM.users.READ,
ZohoPeople.attendance.READ, ZohoSign.documents.READ, ZohoMail.messages.CREATE, ZohoMail.messages.READ.
Second token (13 Dec 2026, same Self Client): `app_secrets.zoho_apps_refresh_token` – read-only
WorkDrive.team/teamfolders/files.READ + ZohoForms.forms.READ (Forms portal Surreyimmigrationconsultancy1), for the
filing email's "time across Zoho apps". Final scopes: WorkDrive.team/teamfolders/files/teamfolders.admin.READ +
ZohoForms.api.forms.READ + ZohoForms.api.records.READ. **Forms works**: `zoho.forms_records()` counts entries per officer
by ADDED_EMAILID. **WorkDrive per-person activity is NOT available by API** (another member's recentfiles = 401 R008),
so the email shows "Tracked by management in WorkDrive reports". The main `zoho_refresh_token` was NOT changed.

### Security of this PUBLIC repo (checked 14 Dec 2026)
Public on purpose: GitHub Actions minutes are free and unlimited only for public repos (this repo uses roughly
1,500–2,500 min/month – more than the 2,000 free minutes of a private repo). Safe because: no secret is in any file or in
git history (scanned); GitHub secret scanning + push protection are ON; no workflow runs on pull_request, so outsiders'
pull requests/forks can never run with our secrets; self-heal only reacts to runs of THIS repo; Action logs print counts
only; all Supabase tables have RLS (only signed-in admins / the AI reader role see data; `anon` sees nothing).
Settings in place (14 Dec 2026, both repos; S-dashboard is PRIVATE, so GitHub secret scanning is not available there): Actions → "Require approval for all external contributors"; Workflow
permissions → "Read repository contents"; ruleset "Protect main" (block force pushes + restrict deletions, NO pull-request
rule so normal pushes still work); Dependabot alerts + dependency graph ON. Never add a `pull_request_target` trigger.

## 9. How to change common things (where to edit)

| Change | Edit | Also update |
|---|---|---|
| Personal monthly / deadline / branch target | **Dashboard → Targets tab** (no code change) | – |
| Branch manager, CC | `settings.yaml` → `branch_managers`, `branch_report_cc`, `ludhiana_staff_cc`, `boss_to` | runbook 3b / 9 |
| Karnal staff / someone out of scope | `settings.yaml` → `branches.karnal` / `out_of_scope_users` | runbook 2b |
| Grace, one-day relief, pause warnings for a person | `settings.yaml` → `grace_until` / `relief` / `warning_pause` | runbook 2d |
| Office holiday | `settings.yaml` → `offices.<office>.holidays` | runbook 1 |
| Email look / text | `worker/src/email_engine.py`, `email_engine_extra.py`, then `python worker/tools/build_previews.py` | upload both files to the Claude project |
| Weekly look (6 themes, rotates every Monday by itself) | `worker/src/themes.py`; `settings.yaml` → `email_theme` (`enabled`, `fixed`) | previews in `templates/previews/themes/` |
| Warning rules | `worker/src/rules.py` | runbook 4 |
| What is counted (calls, overdue, retained…) | `worker/src/data.py` | runbook 3, this file §5 |
| Send times | workflow `cron:` lines **and** `supabase/email_triggers.sql` (same UTC times) **and** the Claude.ai tasks | this file §3 |
| Backup live / test | repo variable `TEST_MODE` (0 = live) | – |
| Claude out of usage → GitHub sends at Claude's times | run `supabase/claude_off_mode.sql` (A + C, set the reset date) | §3b |

The Claude.ai project must hold the same text as this repo: `docs/RUNBOOK.md` → project doc
`claude/surrey-daily-email-runbook.md`, `worker/src/email_engine.py` → `claude/surrey-email-engine.py`,
`worker/src/email_engine_extra.py` → `claude/surrey-email-engine-extra.py`. After changing one side, copy it to the other.

## 10. Change log
- 2026-12-24 – Mannveer: **Canada staff check-in / check-out in Surrey (PT) time** (runbook 12.1). Zoho People answers in India time for everyone;
  `data._t(v, tz, src)` converts for branch `surrey_canada` only (staff email, Jasmine's branch report, result-day activity). India unchanged.
  Do not use Zoho's own Late_In / Early_In for Canada: Zoho still counts UTC-8 there, BC is UTC-7 all year, so they are 1 hour off.
- 2026-12-23 (later) – Mannveer: **deactivated staff's retained clients still count for their branch** (runbook 3b). `data.branch_members_all()`
  reads Zoho users `AllUsers` once per office; branch-manager and boss totals count deals of active + deactivated report-role users; the
  branch report adds "Includes N retained this month by former team members". Log prints counts only. Per-person emails unchanged.
- 2026-12-23 – Mannveer: new Canada role **Sales and Filings Coordinator** gets the daily emails. role id `1126240000021359063` added to
  `settings.yaml → offices.canada.roles` (Gurinder Singh, Pooja Sharma on 23 Dec), so they get the 9:30 AM PT staff report + 3 PM reminder, are in Jasmine's
  branch report, the boss report and the marketing report, follow the same warning rules, and without a personal target share the Surrey
  branch remainder like a counselor.
- 2026-12-21 – **Absent / on leave on the report day = result email in the same run** (runbook 12.8, `run.py send_carried_results`,
  `present_again`): no check-in wait any more; achievers who were absent also get it (and their warnings removed are saved); it is sent before the
  branch manager report so the manager sees it; a failed send is kept in `deadline_carry` for the next run.
- 2026-12-21 – **Result day at 12:00 PM** (runbook 12.9, `result_day.py`, `result_engine.py`, `settings.yaml result_day`): no 9:30 AM
  staff email for the result branch; branch manager gets a professional Result Day Notice at 9:30 (pending work before 11:30 AM); at
  12:00 the 11:30 run sends every result + the branch report. Achieved = **all warnings removed** (`deadline_cleared`). Warning 4 =
  official termination letter (Annexure = report of the period); branch report says "<name> is terminated". Emails say "management
  approval", never Mannveer's name. KPI boxes: no flex (Zoho drops flex-wrap). Graphics `*-v3`: light, sharp, 2–3 words. Writer
  sign-off never doubles "– Mannveer". Warning 3 from the 20 Dec target and the Warning 4 letter approved by Mannveer.
- 2026-12-16 – Mannveer: **no uneven boxes, no box alone on a line**. `kpis()` (email_engine.py): all boxes of one email have the
  same height (one number size; label area reserves the longest label's lines – `_label_lines()`, em-based, + `.m1–.m4` phone /
  `.d1–.d4` desktop classes; flex stretches each row). `rows2` now flows WITH the first list (staff 5+5 = 4+4+2 on phones, was
  4+1+4+1). `_kpi_layout(n)` picks width / min-width (+ `.k3/.k4` @media) so rows split evenly: 3 = one row · 5 = one row desktop,
  3+2 phones · 10 = 5+5 desktop, 4+4+2 phones. Measured box area: 290–360 px on 360–430 px phones without @media, 340–410 with.
  Boss 🏁 target cards and 🎯 office cards = one table row (`card_row()`), equal in every mail app. Checked with Playwright on all
  28 templates (320–1200 px, with/without <style>, with/without flex): 0 uneven, 0 lone boxes on phones and desktop.
  Only gap: 5 boxes in a 480–560 px window that drops <style> still show 4+1 (no phone is that wide).
- 2026-12-13 – **India filing department emails** (§4b): 10 AM report + 4 PM reminder, second-payment collection targets,
  where-to-collect list, 24-hour stage rule, attendance. Dashboard tab *Filing targets*. TEST only (Mannveer) until he says live.
- 2026-12-11 (morning) – Mannveer: **staff must never see that emails are automated.** No "automated / generated /
  system / AI" words in any email: header badge = "CRM Performance Desk", chips = weekday + work habits, no footer line,
  boss note about the backup removed. Kiro's text is refused (fixed text used) if it contains such words (`writer.ROBOT`).
- 2026-12-11 (morning) – Mannveer: **brand colour is red** → all 6 weekly looks are red gradients / red blends.
  **Self-heal + watchdog** (§3d): failed jobs are re-run or fixed by Kiro under strict safety rules with a live dry run
  before any push; hourly watchdog starts missed slots and keeps the workflows switched on.
- 2026-12-11 (later) – Mannveer **paused the Claude.ai email tasks**: GitHub Actions is now the main sender at Claude's
  times (Claude-off mode permanent, switch-back job inactive). **Weekly look** (`worker/src/themes.py`): every email
  (staff, 3 PM, branch, preview, boss, target result) gets one of 6 tested looks – Surrey Crimson, Scarlet Glow, Red Noir,
  Wine Red, Rose Red, Red & Gold – all red (brand colour) – changing every Monday by itself: header layout, banner icon, a band with
  day + work-habit chips (change daily), a colour strip that changes daily and a weekly motto. Kiro writes
  the motto once a week (checked: no digits, no names, no HR words; else a fixed motto) and it is kept in
  `worker_state` → `email_theme.json`. Red / green / amber keep their meaning in every theme. The AI never changes
  HTML, numbers or warnings. Very long emails get a compact band (Zoho size limit).
- 2026-12-11 – **Deadline result day (runbook 12.8, `worker/src/deadline.py`)**, asked by Mannveer: on the first email after a
  deadline every person gets 🏆 achieved / ⏳ payment confirmation pending (Deals `Initial_Payment_Request` ticked, not confirmed –
  ask accounts + branch manager) / ⚠️ not achieved (strict, why, justification, meet the branch manager, **+1 warning level once per
  deadline**, `deadline_warned` in strike_log; switch `rules.deadline_miss_warning`). New targets are announced with a day-by-day track.
  Branch manager gets the result scoreboard, payments to confirm, call-in list + meeting steps and a focus guide; boss gets the result
  and "branch managers behind target – problem and solution". Sunday deadlines (20 Dec) show their result in the Monday email.
  Same day, Mannveer: **one warning per day** (a missed target does not add a second level when the daily rules already raised it),
  no warning pause active any more, absent people get a separate "Retainment Target Result" email once they check in, and branch
  managers get a daily 💳 list of deals with Initial Payment Request ticked but not confirmed (to send to accounts).
- 2026-12-10 (afternoon) – **Targets moved to the dashboard Targets tab** (Supabase `targets`, `branches.monthly_target`;
  `worker/src/targets.py`). Deadline targets now have their own start/deadline dates per person (any month); boss
  report lists who missed each deadline. Kiro (`KIRO_API_KEY`) now writes the personal text in Mannveer's voice.
  Dashboard: Sign in with Zoho + email code through Zoho Mail (S-dashboard AGENTS.md).
- 2026-12-10 (phones) – Mannveer: phones must show the SAME layout as desktop (side-by-side tiles, cards and
  full tables), only smaller – a stacked mobile layout made emails far too long. The @media block in
  `email_engine.py` only shrinks text/spacing; never add stacking/hiding rules again. Checked at 360/390 px:
  every template fits (320 px phones: boss/branch tables scroll ~25 px). Screenshots refreshed.
- 2026-12-10 (later) – Claude weekly limit used up until Mon 14 Dec: "Claude-off mode" ON (GitHub sends at Claude's
  times, auto switch-back 14 Dec). Our own [COPY]/[TEST]/[DRAFT] emails no longer make the backup wait 15 minutes.
  Supabase sync now also stores converted leads (Zoho hides them in normal queries).
  Backup fixed text now written like Claude's emails (intro with pending / calls / notes / target, 0:00-duration
  calls under "not correct", personal sign-off by mood – runbook 11.7). Still only real numbers, no AI.
- 2026-12-10 – Backup made reliable and accurate: on-time start from Supabase pg_cron (GitHub cron was 7–13 h late,
  so the backup never sent anything); late runs show a warning; no double warning levels; Indresh warning pause
  (`warning_pause`); overdue = due before today; retained-client exclusion (4a.1); level 3+ → "[DRAFT – NOT SENT]"
  to Mannveer; boss "Warnings issued" from the Sent folder; 11 Dec boss decision lists who missed the 10 Dec target;
  email size guard; copies sent once per day.
- 2026-12-07 – 10 December deadline targets for Ludhiana (staff block + branch table).
- 2026-12-05 – Repo created: templates, backup sender, daily copy workflow, runbook, personal targets,
  retainment-check justification, leads-vs-retained 6-day chart, Note from Mannveer, attendance block.
