# Surrey Immigration – Daily CRM Email System

> **AI / developer?** Start with [AGENTS.md](AGENTS.md) – full system map, rules, schedules and gotchas.

All the daily Zoho CRM emails for Surrey Immigration Consultancy (Ludhiana, Karnal, Surrey BC):
templates, the sending code, the schedule, and the rules.

**Main sender:** Claude.ai scheduled tasks.
**Backup sender:** GitHub Actions in this repo. It runs about 45 minutes after each Claude run,
checks the Zoho Mail **Sent** folder, and sends **only the emails that are missing**
(for example when the Claude usage limit is reached). An email is never sent twice.

**On time:** GitHub's own timer starts runs hours late, so Supabase (pg_cron) starts the workflows
at the exact minute through the GitHub API – see [`supabase/email_triggers.sql`](supabase/email_triggers.sql)
and AGENTS.md §3b. A run that still starts late sends nothing and shows a yellow warning.

```
 Claude.ai task (9:30)  ──sends──►  Zoho Mail  ──►  Sent folder
                                                      ▲
 GitHub Action (10:30) ──checks Sent folder───────────┘
        │  already there?  → skip
        └─ missing?        → build the same email from live Zoho data and send it
```

---

## The emails

| Email | Who gets it | Claude sends | Backup checks (GitHub) |
|---|---|---|---|
| Warning preview | Mannveer | 7:00 AM IST | 7:45 AM IST |
| Daily CRM report (India staff) | each Ludhiana / Karnal counselor + OTC (CC Ratika for Ludhiana) | 9:30 AM IST | 10:30 & 11:30 AM IST |
| Branch Manager report – Ludhiana, Karnal | Ratika, Amanpreet (CC Boota Sir, Gurjot Sir) | 9:30 AM IST | 10:30 & 11:30 AM IST |
| 3 PM pending reminder (India) | each India staff member | 3:00 PM IST | 3:45 PM IST |
| Daily CRM report (Canada staff) | Jasmine, Jaismeen (no CC) | 9:30 AM PT | 10:30 & 11:30 AM PT |
| Branch Manager report – Surrey Canada | Jasmine (CC Boota Sir, Gurjot Sir) | 9:30 AM PT | 10:30 & 11:30 AM PT |
| 3 PM pending reminder (Canada) | each Canada staff member | 3:00 PM PT | 4:00 PM PT |
| Boss report | Boota Sir, Gurjot Sir | 6:00 PM PT | 7:30 & 8:30 PM PT |

Monday–Saturday only. Sundays and office holidays are skipped.

### What is inside a staff email
- KPI cards (leads, calls, notes, overdue, converted, retained)
- 🕘 **Attendance**: check-in time, check-out time, hours. If check-in **or** check-out is missing
  (and it was not an approved half day) the email asks the person to reply with the reason
  and apply a regularization.
- 💬 **Retainment check** when a counselor retained 0 clients: *"Yesterday you had 8 leads assigned to you
  and 3 leads you created. You made 24 calls, but no client was retained"* + month vs goal, and 3 questions
  to answer by reply (why, who will retain this week, what is blocking). OTC staff are not asked.
- 🎂 Birthday / 🏅 work-anniversary banner, festival banner (Diwali, Christmas, Vaisakhi, Canada Day…)
- Monthly goal ring and 6-day trend chart (when the data is given)
- Warning ladder, pending leads and overdue items with direct CRM links
- Personal sign-off from Mannveer

Branch reports add an **attendance table** (who missed check-in / check-out) and a
**"no retainment – justification needed"** list for the branch manager.

### All email templates (sample data)
Open the HTML in a browser, or look at the screenshots (desktop + phone).

| Email | HTML | Desktop | Phone |
|---|---|---|---|
| Staff daily – reminder, missing check-out, retainment justification, goal, 6-day chart | [html](templates/previews/staff_reminder_justification.html) | [png](templates/screenshots/staff_reminder_justification_desktop.png) | [png](templates/screenshots/staff_reminder_justification_phone.png) |
| Staff daily – all clear + birthday | [html](templates/previews/staff_all_clear_birthday.html) | [png](templates/screenshots/staff_all_clear_birthday_desktop.png) | [png](templates/screenshots/staff_all_clear_birthday_phone.png) |
| Staff daily – Warning 1 (strict) | [html](templates/previews/staff_warning_strict.html) | [png](templates/screenshots/staff_warning_strict_desktop.png) | [png](templates/screenshots/staff_warning_strict_phone.png) |
| 3 PM pending reminder | [html](templates/previews/reminder_3pm.html) | [png](templates/screenshots/reminder_3pm_desktop.png) | [png](templates/screenshots/reminder_3pm_phone.png) |
| Branch manager report | [html](templates/previews/branch_manager.html) | [png](templates/screenshots/branch_manager_desktop.png) | [png](templates/screenshots/branch_manager_phone.png) |
| Boss report | [html](templates/previews/boss_report.html) | [png](templates/screenshots/boss_report_desktop.png) | [png](templates/screenshots/boss_report_phone.png) |
| 7 AM warning preview (Mannveer) | [html](templates/previews/warning_preview.html) | [png](templates/screenshots/warning_preview_desktop.png) | [png](templates/screenshots/warning_preview_phone.png) |

Rebuild them after a design change: `python worker/tools/build_previews.py`

![Staff email](templates/screenshots/staff_reminder_justification_phone.png)

---

## Daily copy to Mannveer (to forward)

Workflow **Daily copy of all emails to Mannveer** sends every email ONLY to mannveer@surreyic.com,
with `[COPY]` in the subject and a blue box at the top: *"COPY FOR MANNVEER – please forward · To … · CC …"*.
It never emails staff and never changes warning levels.

| Copy | Time |
|---|---|
| India staff + Ludhiana + Karnal branch reports | 9:35 AM IST |
| India 3 PM reminders | 3:05 PM IST |
| Canada staff + Surrey Canada branch report | 9:35 AM PT |
| Canada 3 PM reminders | 3:05 PM PT |
| Boss report | 6:05 PM PT |

Run by hand: Actions → *Daily copy…* → Run workflow → `what` = all / india-staff / india-3pm / canada-staff / canada-3pm / boss.

**Cost: free.** This repo is public, so GitHub-hosted runners have no minute charges.

## Folders

```
README.md                       this file
surrey-logo-300.png / -600.png  logo used inside every email (raw GitHub URL – do not move)
templates/previews/             sample HTML of EVERY email (fake data)
templates/screenshots/          desktop + phone screenshots of every email
worker/tools/build_previews.py  rebuilds the previews
worker/                         the backup sender (Python)
  src/email_engine.py           staff + boss email templates
  src/email_engine_extra.py     3 PM reminder + branch manager templates
  src/run.py                    main program: staff | reminder | preview | boss
  src/data.py                   reads Zoho CRM / People / Sign (read-only)
  src/rules.py                  warning rules (the code decides warnings, never the AI)
  src/zoho.py                   Zoho API client + Sent-folder check
  src/state.py                  warning levels / sent log in Supabase (private)
  src/writer.py                 optional AI text (off by default)
  config/settings.yaml          offices, roles, branches, targets, CC rules, holidays
docs/RUNBOOK.md                 full rules the Claude.ai tasks follow
.github/workflows/backup-emails.yml   the backup sender (job input = on-time slot)
.github/workflows/copy-to-mannveer.yml the daily [COPY] to Mannveer
supabase/email_triggers.sql     Supabase pg_cron jobs that start both workflows on time
```

---

## What is NOT in this repo (on purpose – the repo is public)

- **No passwords or keys.** Zoho keys live in the private Supabase table `app_secrets`.
- **No warning levels, sent emails or staff birthdays.** They live in the private Supabase table
  `worker_state` (`strike_log.json`, `three_pm_log.json`, `sent_log.json`, `staff_dates.json`).
- **No email copies.** The workflow does not upload email HTML, because Actions logs of a public
  repo can be read by anyone. Logs show only record IDs.

---

## One-time setup (Mannveer)

1. GitHub → this repo → **Settings → Secrets and variables → Actions → New repository secret**
   - `SUPABASE_SERVICE_ROLE_KEY` = Supabase → project *surrey-dashboard* → Project Settings → **API Keys** → **Secret keys** → `default` (starts with `sb_secret_`). The legacy `service_role` key also works.
   That is the only secret needed. (Optional: `ZOHO_CLIENT_ID`, `ZOHO_CLIENT_SECRET`, `ZOHO_REFRESH_TOKEN`
   override the values stored in Supabase.)
2. **Test:** Actions → *Backup emails* → **Run workflow** → mode `preview`, dry `false`.
   Mannveer gets one `[TEST]` email.
3. **On-time start:** make a GitHub fine-grained token (this repo only, Actions: read & write), save it in
   Supabase `app_secrets` as `github_dispatch_token`, and run `supabase/email_triggers.sql` in the Supabase
   SQL editor (steps are at the top of that file).
4. **Go live:** Settings → Secrets and variables → Actions → **Variables** → `TEST_MODE` = `0`.
   While `TEST_MODE` is `1` (the default) every backup email goes only to mannveer@surreyic.com
   with `[TEST]` in the subject.

### Run by hand
Actions → *Backup emails* → Run workflow:

| mode | office | what it does |
|---|---|---|
| `staff` | india / canada | 9:30 staff emails + branch report(s), only the missing ones |
| `reminder` | india / canada | 3 PM reminders, only the missing ones |
| `preview` | india | warning preview to Mannveer |
| `boss` | (any) | boss report |

`day` = report day (YYYY-MM-DD, optional). `dry = true` builds the emails without sending.

### Run on a computer
```bash
cd worker
pip install -r requirements.txt
export SUPABASE_URL=https://pjwuyoyaniobllmtulbh.supabase.co
export SUPABASE_SERVICE_ROLE_KEY=...      # never commit this
python src/run.py staff --office india --dry
```

---

## Safety rules built in

- Zoho CRM, Zoho People and Zoho Sign are **read-only**. Mail is send-only from mannveer@surreyic.com.
- Nothing is ever deleted.
- If Claude sent one of these emails in the last 20 minutes (its run is still going), the backup waits 15 minutes and checks again.
- If the Sent folder cannot be checked, the backup sends **nothing** (better a missing email than a double).
- Warning level 3 and above is never sent to the employee: Mannveer gets it as `[DRAFT – NOT SENT]`.
- A warning level is never raised twice for the same day, and the backup only changes the level of people it emailed itself.
- A run that starts outside its local time window sends nothing (GitHub can be hours late).
- If CRM data looks empty, nothing is sent.

## Changing things
- Targets, CC, branches, holidays, grace periods → `worker/config/settings.yaml`
- Email design → `worker/src/email_engine.py` / `email_engine_extra.py`
- Times → `.github/workflows/*.yml` **and** `supabase/email_triggers.sql` (times are UTC: IST = UTC+5:30, BC = UTC-7)
- Full "where to edit" table → AGENTS.md §9
- Rules → `docs/RUNBOOK.md` (also kept in the Claude.ai project)

Maintained by Mannveer Singh · CRM Administration · Surrey Immigration Consultancy
