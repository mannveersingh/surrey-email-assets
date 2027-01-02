# HISTORY.md – what was asked and done in past AI chats

**Read this after AGENTS.md.** It is the memory of every past AI (Claude Code) session on this system, so a new AI
does not ask Mannveer things he already answered or undo decisions he already made.
AGENTS.md = how the system works today. docs/RUNBOOK.md = the email rules. This file = **why it is like this and
what Mannveer asked for**, in date order. Newest decisions win.

> Public repo: no secrets, no warning levels or other private staff data here (AGENTS.md rules 5–6).
> Add a new section at the bottom after every session (date, what Mannveer asked, what was done, what is open).

---

## How Mannveer likes to work (read this first)

- He writes short messages, often in CAPITALS and with typos – read for meaning, not wording.
- **Do the work yourself** when you can ("can you do all the things by yourself"). Use the Claude in Chrome
  extension for Zoho / Supabase / Vercel / GitHub web pages. Stop only for things that need his own click:
  generating tokens, typing passwords or codes, accepting a Zoho permission screen.
- Explain results **in simple words**, with short tables. Say what you checked against live Zoho.
- He wants **staff, branch managers and bosses to always get their emails on time, with accurate numbers**,
  even when Claude usage is used up.
- He wants the repos' .md files kept up to date **"so any AI can understand"** – after every change, update
  AGENTS.md (both repos), docs/RUNBOOK.md and this file.
- When his Claude limit is used up, he does **not** want to be asked to verify – just switch on Claude-off mode
  with the new reset date (AGENTS.md §3b).
- Targets are set by him in the **dashboard Targets tab**. Never tell him to edit targets in code.
- Never disable the Claude.ai scheduled tasks. Never delete anything without asking.

## The two repos and the services

| What | Where |
|---|---|
| Email system (this repo) | github.com/mannveersingh/surrey-email-assets – templates, runbook, GitHub Actions backup |
| Dashboard | github.com/mannveersingh/S-dashboard → s-dashboard-ecru.vercel.app (has its own AGENTS.md) |
| Database | Supabase project "surrey-dashboard" – Zoho sync every 10 min, worker_state, targets, email_log, pg_cron triggers |
| Main sender | Claude.ai scheduled tasks in the project "Surrey Immigration user Daily activity" |
| AI writer for backup emails | Kiro (kiro.dev) CLI, repo secret `KIRO_API_KEY`, model Claude Sonnet |

---

## Timeline

### 19 Nov 2026 – logo
- Surrey logo added (`surrey-logo-300.png`, `-600.png`) for the email header, served from raw.githubusercontent.com.

### 4 Dec 2026 – "why git action is failed"
- At that time the repo had no workflows at all, so nothing had failed here. Mannveer was asked for the link of the
  failing run (it was probably another repo). No change made.

### 5–7 Dec 2026 – the email system moved into this repo
- Built the full system: templates (`worker/src/email_engine*.py`), GitHub Actions backup sender, daily
  "[COPY]" workflow to Mannveer, runbook copy, README.
- Fixes: COQL max 2 conditions per bracket (`nest_where`), new Supabase `sb_secret_` keys, intro greeting, full
  pending count.
- Added: retainment-check justification, leads-vs-retained 6-day chart, monthly personal targets, "Note from
  Mannveer", attendance block, warning-preview email, gallery of all templates + screenshots.
- 7 Dec: 10 December deadline targets (1–10 Dec) for Ludhiana staff.

### 9–10 Dec 2026 (night, IST) – "keep sending when Claude usage is full"
**Asked:** Claude usage was full. GitHub Actions must send every email (staff, 3 PM reminders, branch managers,
boss) on time with accurate data and professional templates; audit both repos and the dashboard; update all docs so
any AI can understand.

**Mannveer's decisions:** go **live** (`TEST_MODE=0`); data read **directly from Zoho**; do the timer fix in his Chrome.

**Done:**
- Found the real problem: GitHub's `schedule:` started runs **7–13 hours late**, so the backup had never sent
  anything. Fix: **Supabase pg_cron → GitHub `workflow_dispatch`** at the exact minute (`supabase/email_triggers.sql`,
  14 jobs `email-*`, token `github_dispatch_token` in `app_secrets`, **expires 10 Dec 2027 – renew it**).
  Mannveer generated the token himself (AI does not type tokens).
- Accuracy fixes (commit 54ef96b): a warning pause for one person (`warning_pause`), no double warning level for the same day
  (`last_judged`), overdue = due before today, retained clients excluded, level 3+ → "[DRAFT – NOT SENT]" to Mannveer,
  boss "Warnings issued" counted from the Sent folder, 11 Dec boss list of who missed the 10 Dec target, email size guard.
- Two staff members' warning levels in Supabase were corrected by hand to match the warnings they really got –
  Claude.ai runs had stopped writing levels to `worker_state` after 7 Dec. Claude runs must write `last_judged`
  (runbook 12.5).
- **"Can Supabase sync everything?"** – it missed **converted leads** (Zoho hides them in normal Leads queries).
  Fixed in S-dashboard `zoho-sync` (commit 58da1f2) and backfilled from 1 Oct; emails count them too (commit 098fe75).
  December then matched Zoho exactly (leads, calls, tasks, notes, deals, retained). Still **not** synced: deleted
  records, Meetings/Events, Contacts, Zoho Sign (emails read Zoho directly, so they are not affected).
- Confirmed every active Claude.ai task is covered by a backup job (table in AGENTS.md §3).

### 10 Dec 2026 – Claude weekly limit used up until Mon 14 Dec
**Asked:** "send email at time of Claude by git action, do not need to verify"; check the 10 Dec target; check the
templates match the PDF of a real Claude email; make templates accurate and fully responsive; use Kiro API key for
Claude-like text; recover the dashboard password.

**Done:**
- **Claude-off mode ON** (`supabase/claude_off_mode.sql`, commit 7fedb90): backup's first slot moved to Claude's own
  times (7:00 / 9:30 / 15:00 IST, 9:30 / 15:00 / 18:00 PT). Job `email-claude-back-on` switches back by itself
  **Mon 14 Dec 2026 00:00 UTC**. Our own [COPY]/[TEST]/[DRAFT] mails no longer delay the backup.
- Templates in GitHub were confirmed identical to the Claude project files and the PDF. Backup text rewritten to
  sound like Claude's (real-number intro, 0:00-duration calls under "not correct", personal sign-off) – commit c4931e2.
- **Phones:** Mannveer wants the **same layout as desktop, only smaller** – stacking made emails far too long.
  Never add stacking/hiding CSS again (commit 34dab4a).
- **Kiro writer** (commit 89ae2d1): `worker/src/writer.py`; Kiro writes intro / done / not-correct / tips /
  sign-off in Mannveer's voice; every number is checked, otherwise the fixed text is used. Secret added 10 Dec; test run
  showed "Writer: Kiro … wrote text for 8 of 8 people".

### 10 Dec 2026 (day) – dashboard sign-in, Targets tab
**Asked:** what was pending from the morning (PC was off); reset password / add team members; the Supabase email
link did not work – remove it and add a login without a password; "Sign in with Zoho" too; do it all yourself via
the Chrome extension; make sure both repos, Actions and templates are up to date; **a Targets tab where he types
targets with dates and the emails read them**; "is this information up to date".

**Done (S-dashboard):**
- Supabase email link removed (free plan sends from a shared address, ~2/hour, Zoho Mail drops them).
  New sign-in: **Sign in with Zoho** (new Zoho API Console client "Surrey dashboard login"; the Self Client used by
  emails/sync was not touched) · **Email code** sent through Zoho Mail from mannveer@surreyic.com · Password.
  Vercel env: `SUPABASE_SERVICE_ROLE_KEY`, `ZOHO_LOGIN_CLIENT_ID`, `ZOHO_LOGIN_CLIENT_SECRET`.
  **Add a team member = add one row in the `admins` table** (everyone in it sees all data).
- **Targets tab** (`/targets`, commit 73c5944): branch monthly targets, personal monthly targets (stay until
  changed), deadline targets with start + deadline date. Emails read them each run via `worker/src/targets.py`
  (commit 5986a08); `settings.yaml` targets are fallback only.
- Dashboard numbers checked against live Zoho (retained matched exactly; "Assigned" is higher than Zoho's list
  because converted leads are added back). Warning badges were stale – now a trigger on `worker_state` keeps them in
  sync with the emails (commit 65c8d4b).

**Left open for Mannveer:** before Claude is back on **Mon 14 Dec**, upload the updated
`surrey-daily-email-runbook.md` (same as `docs/RUNBOOK.md`) to the Claude.ai project, replacing the old one, so
Claude runs also read targets from the dashboard. An AI here cannot reach Claude.ai projects.

### 11 Dec 2026 – this file
- Mannveer asked that every past chat be remembered in an .md file any AI can understand → this file.
- The three loose files in the repo root (`surrey-daily-email-runbook.md`, `surrey-email-engine.py`,
  `surrey-email-engine-extra.py`) are byte-identical to `docs/RUNBOOK.md` and `worker/src/email_engine*.py`.
  They are untracked; he was told he can delete them (do not delete them yourself).

### 11 Dec 2026 (early morning IST) – 10 Dec target result + 20 Dec target
**Asked:** in today's emails to Ludhiana staff: congratulate everyone who reached the 10 Dec target (with an achievement
graphic); if someone reaches it only with deals where **Initial Payment Request** is ticked but payment not confirmed, a
little congratulation + "ask the accounts department and the branch manager to confirm the payment"; if not reached even
then: strict tone, written justification, go to the branch manager and explain, **warning (+1 on any existing level)**, why
they did not reach it, complete it as soon as possible. Branch manager email: who achieved, whose payment confirmation is
pending, who missed (call them into the office, listen, resolve) and how to reach the goals. Announce the new **20 Dec**
target (set in the dashboard). Boss email: branch managers who are not doing well – problem and solution. Use this
automatically for every future deadline. Emails must look professional, have graphics, be responsive and accurate.
Main goal: **retainment targets**.

**Done (runbook 12.8, `worker/src/deadline.py`, commits 7ad2225 … 1d19e30):**
- Zoho field found: Deals `Initial_Payment_Request` (boolean). Accounts use `Initial_Payment_Confirmation` + `Reason_of_loss`.
- Result per person: 🏆 achieved / ⏳ payment confirmation pending / ⚠️ not achieved, with HTML graphics (trophy medal,
  hourglass, warning medal, progress bars, "why" tiles) and a 🚀 NEW TARGET block with a day-by-day track.
- Missed target = +1 warning level, once per deadline (`deadline_warned` in strike_log; switch `rules.deadline_miss_warning`).
  Level 3+ is still only a draft to Mannveer (hard rule). Warning pauses (settings `warning_pause`) respected. Absent on result day → result and
  warning carried to the person's next email.
- Branch manager: result scoreboard, payments to confirm, "call each into your office" with meeting steps, focus guide.
  Boss: result per branch + "branch managers behind target – problem and solution" (daily when a branch is behind pace).
- Sunday deadlines (20 Dec 2026) show their result in the Monday email.
- Live check 11 Dec (report day 10 Dec): every count matched Zoho checked by hand (who achieved / missed is in the emails and
  Supabase, not here – public repo). One person reached level 3 in one day (existing warning + serious miss + missed target),
  so that email went to Mannveer as a draft only. Public Actions logs print totals only, never per-person results.
- [COPY] versions of the 11 Dec India emails were sent to Mannveer before 9:30 IST (so the 9:35 copy run skips them).

**Follow-up the same morning (Mannveer):** only **one warning per day** (a missed target no longer adds a second level when the
daily rules already raised it); the one warning pause that was active was removed; a missing 1–10 Dec deadline target was added to
the dashboard Targets table with the number Mannveer chose (row written by Claude on his instruction – normally only he edits targets);
someone absent on the result day gets a separate "Retainment Target Result" email as soon as they check in; branch managers get a daily
💳 list of deals with Initial Payment Request ticked but not confirmed, with the instruction to send them to accounts.
Two pushes were blocked by the auto-mode privacy check because the text named staff with warning data – keep names, levels and
results out of this public repo, its commit messages and the Actions logs.

### 11 Dec 2026 (early morning IST, later) – Claude tasks paused, weekly email look
**Asked:** add graphics to every email template and change the style so the emails do not look the same every day; the
look must update **every week automatically** (Kiro allowed), with no human work, but data must stay accurate. Mannveer
**paused all his Claude.ai email tasks** – GitHub Actions must send every email at Claude's times. Update GitHub
Actions, both repos, Supabase and the dashboard, keep this file updated, everything professional.

**Done:**
- Supabase: Claude-off mode (GitHub at Claude's times) is now **permanent**. The automatic switch-back job
  `email-claude-back-on` was switched **off** (`active = false`), not deleted. If the Claude tasks are ever switched back
  on, run PART B of `supabase/claude_off_mode.sql` first. AGENTS.md §2/§3/§3b, runbook 1 + 12.4 and the workflow
  comment now say GitHub is the main sender.
- `worker/src/themes.py`: 6 tested looks, ALL RED as Mannveer asked (Surrey Crimson, Scarlet Glow, Red Noir, Wine Red, Rose Red, Red & Gold – red gradients and red blends),
  one per ISO week, chosen by the week number (no state needed, every run in a week looks the same). Each has its own
  colours, header layout (classic / centered / "CRM Performance Desk" badge), a banner icon per email kind
  (📊 ⏰ 🏢 📈 🛡️ 🏆), a band with chips (weekday + work habits + weekly focus), a colour
  strip that shifts every day and a weekly motto. Applied in `shell()`, so every template gets it. Red / green / amber
  keep their meaning.
- Kiro writes the motto + focus once per week (first run of the week) – checked: no digits, no names, no HR words, short
  plain text, not a repeat; else a fixed motto. Stored in `worker_state` → `email_theme.json`. A dry run never saves it.
  The AI never changes HTML, numbers, warnings or recipients.
- Size: the font list was shortened and very long emails get a compact band (motto only), so the Zoho ~60 KB limit
  is still respected (net change on the biggest emails under 1 KB).
- Switch: `settings.yaml` → `email_theme.enabled` (false = classic red) or `fixed: navy` etc. to keep one look.
- Previews: `templates/previews/` (this week's look) and `templates/previews/themes/` (all six, staff + branch).

### 11 Dec 2026 (morning IST) – red looks + self-heal
**Asked:** "our important brand colour is red – gradient in red or blending in red"; and "everything automated without
human intervention – all GitHub Action jobs done; if any error comes, correct or heal it with Kiro; make sure GitHub
Actions keeps working".

**Done:**
- The 6 weekly looks are now all red: Surrey Crimson, Scarlet Glow, Red Noir (charcoal → red), Wine Red, Rose Red,
  Red & Gold. Same rotation (one per ISO week), same safety (red/green/amber meanings kept).
- `self-heal.yml` + `worker/tools/heal.py` (AGENTS.md §3d): failed email jobs on main are started again (temporary
  problems) or fixed by Kiro (code errors). A fix is used only if it passes strict safety rules (cannot touch test mode,
  recipients, sending, duplicate checks, warning levels, state; no shell/eval/env/URLs/deletes) AND a live dry run. Login /
  token problems go to Mannveer by email. Every heal sends Mannveer a short report. Daily limits stop loops.
- Hourly watchdog (Supabase pg_cron `email-watchdog`): starts any send slot with no successful run, keeps the three
  workflows switched on (GitHub's 60-day auto-disable), warns once a day if the Supabase → GitHub token stops working.
- Every run now has a readable name (its job), so the watchdog and people can see which slot ran.
- Tested end to end on a throwaway branch: a planted bug made a run fail → Kiro found and fixed it (1 line) → live dry
  run passed → fix pushed (to the test branch only) → job started again → report email to Mannveer.
- Cleanup approved by Mannveer: branches `weekly-themes` (merged) and `heal-test` deleted; 5 old Actions runs whose logs
  showed per-person target results deleted (+2 more test runs, also approved). Logs now print totals only.
- Mannveer: **staff must not know the emails are automated** – no "automated / generated / system / AI" words in any
  email (badge, chips, footer and the boss "backup" note changed; Kiro text with such words falls back to fixed text).

## Session 13 Dec 2026 (evening) – India filing department emails

**Asked (Mannveer):** a professional daily email for the India filing team (Bavneet, Charu, Lovpreet, Nisha Kajal, Priya,
Vishali): check-in/out first; ₹66,000 a day / ₹5,28,000 a month second-payment collection target (Owner = filing officer);
"well done" with a graphic or "serious miss"; month pending + per-day needed; deals to collect from (Application in process /
Second Payment Request) with name, phone, group code and an easy link; 24-hour rule for moving assigned deals to Document
Request; 10 AM report + 4 PM reminder, CC charan@surreyic.ca, sent by GitHub Actions; dashboard tab to set targets;
all test emails to mannveer@surreyic.com first.

**Done:** `worker/src/filing.py`, `filing_engine.py`, `zoho.timeline()`, `settings.yaml filing:` (live false), run.py modes
`filing` / `filing4pm`, workflow jobs `filing` / `filing-4pm`, pg_cron 10:00 & 4:00 PM IST, Supabase `filing_targets`
+ dashboard tab `/filing-targets`. Test emails sent to Mannveer only.

**Later the same night (Mannveer):** due amount = NOC balance; time on Zoho Forms / CRM / WorkDrive; email to all officers
even without check-in/out; fully responsive (desktop layout on phones, every detail visible); CC Ratika too; tell them to
update every field on every deal; a plan of which clients cover the target; Hold deals left out; strict but motivating
check-in/out wording. All done (AGENTS §4b); Forms/WorkDrive need new Zoho permissions.

**Zoho token (23:20):** Mannveer asked Claude to make the Forms/WorkDrive permission itself via the Chrome extension.
Self Client code generated (read-only WorkDrive + Forms), swapped through Supabase pg_net and saved as
`zoho_apps_refresh_token` (main token untouched). Mannveer had to sign in and copy the code (the extension may not read it).
Next: per-officer WorkDrive activity + a working Forms scope, then show both in the filing email.

**Correction (23:34):** the ₹5,28,000 is the target for **11–20 Dec**, not monthly; ₹66,000 per working day. Supabase
`filing_targets` now has periods (start_date, end_date, period_target – migration 0008); email shows a "Target period" card;
dashboard tab Filing targets sets periods. Emails also made to fit a 360 px phone without @media (Zoho Mail drops it).
Workflow got a manual `force` input for re-tests.

## Session 14 Dec 2026 (00:15) – filing head emails
**Asked:** 4 PM without attendance + "serious misses still open – clear or warning tomorrow"; emails for Charan (full name
Charnjeet Kaur, filing head India): 10 AM (CC Ludhiana BM) with team data, warnings, extra effort, retained Ludhiana/Karnal
deals without caseworker, issues + solutions, check-in; 5:50 PM WhatsApp-ready summary (payments + submitted files);
audit everything, all responsive. **Done:** see AGENTS §4b; tests to Mannveer only. Evening test for 12 Dec matched Zoho
(payments and the 5 submitted files matched Zoho exactly). **Open:** branch/boss phone layout.

## Session 14 Dec 2026 (00:49) – GO LIVE filing
Mannveer: caseworker list only Ludhiana/Karnal (not Canada), change the head email subject, then make it live; make sure
repo, Supabase, dashboard, all templates responsive and Actions are fine. Done: filing.live true; test keys moved to
`test:` in worker_state.sent_log (38 entries renamed, none deleted); phone_safe() for every template; 4 filing previews;
live-settings dry run OK (6 officers + head, LIVE).

## Session 14 Dec 2026 (01:00) – template audit
Mannveer: WhatsApp summary must be today's date (it is: `day = today` unless a test passes --day); check ALL templates
incl. previews and themes, fix responsiveness, graphics and icons. Audit script (Playwright): every preview at 360/390/768/1200
px, with and without <style>: page width, broken images, text cut off (scrollWidth > box), elements spilling out of their
box. Fixed: KPI boxes now wrap 3 per row on phones (`min-width:86px`; desktop still 5 per row) and long numbers shrink
(38/300); warning ladder labels shortened ("Mgmt Review") so 5 steps fit; boss office/target cards compact; staff
retainment-check stat labels. Result: 28 templates, 0 issues.

## Session 14 Dec 2026 (12:27) – existing warnings were hidden
Mannveer: this morning's staff emails showed no warning for people who already have one (the dashboard
shows their levels; names and levels are not written here – public repo). Cause: staff email + branch report used the level only when TODAY was a new warning
(`status.startswith("w")`); on a clean day they showed "ALL CLEAR – 0 of 4". Fix: the current level from strike_log is
always shown ("NO NEW MISS TODAY · WARNING 3 – still 3 of 4, N of 30 clean days"), ladder marks it, branch report shows w-level;
tone still follows today (mood_level). Live from the next 9:30 AM run.

## Session 17 Dec 2026 (01:00) – marketing team email
Asked: 9:30 AM Mon–Sat email for the marketing department (CC Boota): yesterday's leads created / assigned / cold /
retained for all 3 offices (Counselor, OTC, Manager + Sales Canada), new leads still untouched on Reema/Rakesh/Boota/
Mannveer, branch tables (name, role, created, cold, owned this month, retained this month, ROI, rank), full cold-lead
list (member, lead, phone, last note); own GitHub Action; Supabase + dashboard Marketing tab. A 2nd daily marketing email
was mentioned but not described yet. Done: AGENTS §4c. 03:28: Boota removed from CC; "Leads assigned" renamed "Leads with team" (108 created vs 111 with team = +4 given by Boota/Mannveer, −1 moved to Reema); full names; new "Suggested for the best leads" section (rule ≥50% calls with proper note added after Palak showed up with 0 notes). 03:48: went LIVE; dashboard Marketing tab gets This month / Last month / Custom range (from 1st of last month); history back-filled from 1 Nov; Sunday data-only run.

**Open questions to Mannveer:** count CAD/GBP payments (convert?) · count instalments SP 2/3/4? · target per officer
(assumed) or whole team? · assigned-time rule OK? · when to switch `filing.live: true`.

## Session 16 Dec 2026 – health check ("make sure everything is good")
Checked only (no code changed): last 400 Actions runs (11–16 Dec) = 0 failures; every pg_cron slot started on the minute
(preview, boss, India/Canada 9:30 + 3 PM, filing 10 AM / 4 PM / 5:50 PM, copies, hourly watchdog). Logs of 15–16 Dec show
real `SENT:` lines (TEST_MODE=0, filing LIVE): India 9 staff + Karnal + Ludhiana branch (3 absent = no email, by design),
Canada 3 staff + Surrey branch, 3 PM reminders, filing 6 officers + head, evening summary, boss, preview; later slots
"Already sent, skip". Kiro wrote all texts; emails 35–48 KB. Repo in sync, compiles, root copies = worker/src + runbook,
no secrets in files or history, 0 secret-scanning / Dependabot alerts. All 28 previews rebuild and fit 360/390 px with and
without <style>. Small: GitHub warns Node 20 actions (checkout@v4, setup-python@v5) – still run; upgrade some day.

**Later the same day – equal boxes:** Mannveer: "sometimes boxes look uneven – make all boxes equal in all templates, more
professional" (screens: warning-preview KPI row; boss 🎯 office cards and 🏁 target cards where "Surrey Canada" wraps).
Done in `email_engine.py` only (AGENTS §10, 16 Dec): KPI boxes same height per email, boss cards as one table row.
Measured with Playwright on every preview (7 widths, with/without <style>, with/without flex): 0 uneven (before: 280).
Previews + screenshots rebuilt; root copy `surrey-email-engine.py` synced; emails ~0.5 KB bigger.
Then Mannveer (staff phone screenshot 4+1+4+1): "why single boxes on their own line – max 3 lines, 4 / 4 / 2, fix in all
templates". Done: both KPI lists flow as one set and rows split evenly (5 → 3+2 phones, 10 → 4+4+2 phones, 5+5 desktop); 0 lone
boxes at 360/390/430/600/768/1200 px with and without <style> (AGENTS §10).

## Session 21 Dec 2026 (01:00) – result day at 11:59 AM, Ludhiana
**Asked (Mannveer):** no 9:30 AM email to Ludhiana counselors on 21 Dec; result emails at **11:59 AM**. Not achieved: strict but not demotivating –
leads received / cold / still pending this month, "why is the target not complete, what is the problem", reply to the email, +1 warning. Achieved: big
congratulations with a big graphic + the new target. Warning 4 = termination letter with a full report of the last 10 days (CRM, Forms, calls) and
"meet the branch manager immediately". Ratika gets 2 emails: 9:30 AM (team has until 11 AM to complete payments and the CRM) and 11:59 AM (who got
what, who to talk with). Normal 9:30 AM emails again the next day. More graphics. Test emails to him first.
**Done:** runbook 12.9 – `result_day.py`, `result_engine.py`, `settings.yaml result_day`, `graphics/`, workflow inputs `test` + `phase`, watchdog slot
`india-result`. The 11:30 AM job waits and sends at 11:59 (no Supabase change needed). Payments confirmed on the result morning count. Termination letter:
draft to Mannveer unless he approves the person privately (secret `TERMINATION_APPROVED`). Public logs no longer show staff ids. The "equal boxes" fix of
16 Dec had never reached GitHub (unfinished merge on the Mac) – merged now.
**Checked:** test emails to Mannveer only (9:30 notice, 11:59 results, branch report, termination draft, Warning 3 draft); numbers match the
dashboard. Wording fixed after reading the tests: the AI opening for a missed target is now firm but motivating (no "no more room" /
"without exception", no blaming one day); the termination letter states facts only. Live on `main` before 9:30 AM. Termination letter and
Warning 3 emails stay drafts to Mannveer unless he approves them.
**Then (02:30) Mannveer asked:** achieved = cancel all warnings and say so; never "Mannveer's approval" → "management approval"; branch report
says the Warning 4 person is terminated; KPI boxes not responsive in Zoho (fixed: no flex, Zoho drops flex-wrap); no "next target starts now"; no
month-leads box in the achieved section; official termination letter; Result Day Notice more professional – result **12:00 PM**, pending work before
**11:30 AM**, "please email me". All done, new graphics (`result-day-noon`, `*-v2`), tests sent to Mannveer and checked in Zoho, live on main.
**Then (03:00):** doubled sign-off "– Mannveer. – Mannveer" fixed (writer strips any ending name, adds it once); graphics redone light, sharp
(no colour reduction) and with 2–3 words only (`*-v3`); emoji row under the trophy removed. **Mannveer approved the termination letter** – the
private secret `TERMINATION_APPROVED` is set, so at 12:00 the letter goes to the person with CC to the branch manager, and the branch report
says "<name> is terminated. The official termination letter was sent … with a copy to you." Tests checked in Zoho, live on main.
**Then (03:15):** Mannveer approved the Warning 3 result email too → `settings.yaml warning3_approved: ["2026-12-20"]` (only a Warning 3
from that missed target is sent, CC branch manager; daily Warning 3s stay drafts). Audit: all Actions runs of 19–21 Dec succeeded and
pg_cron starts were on time; one run at a time (concurrency) + sent log = no double emails; watchdog safe at 12:20; copies, previews,
graphics, YAML and Python all checked; AGENTS rule 8 updated; staff names/levels removed from an old history line (git history still has it).
**Then (03:45):** Mannveer: "send the email to [the absent counselor] also today, no problem she is on leave or absent – on result days email
everyone." Changed (runbook 12.8): a person absent / on leave on the report day now gets the "Retainment Target Result" email in the same 12:00
run (no check-in wait), achievers too (warnings removed and saved – before, an absent achiever got no email and the removal was not saved);
Warning 4 still goes to the termination step (letter only with approval). It is sent before the branch report, so the manager sees it.

## Session 23 Dec 2026 – new Canada role "Sales and Filings Coordinator"
**Asked (Mannveer):** "I want daily email sent to Sales and Filings Coordinator also. This role we add in Canada."
**Then Mannveer asked who is in the role** – Claude checked it itself: a one-off read-only GitHub run (branch only, list encrypted in the
public log, opened only on the Mac): **Gurinder Singh, Pooja Sharma** (both active), role id `1126240000021359063`.
**Done:** role id added to `settings.yaml → offices.canada.roles` (no code change). Result:
the Coordinator is treated like Canada sales staff – 9:30 AM PT report, 3 PM PT reminder, row in Jasmine's branch report, boss report,
marketing report, same warning rules, and (without a personal target) a share of the Surrey branch target. Runbook §2 + 11.x, AGENTS §3/§4c/§10.
**Checked:** YAML loads, all Python compiles.
Mannveer said yes → **live on main 23 Dec 2026 before the 9:30 AM PT Canada run** (the role-check tool stays on branch `sales-filings-coordinator`, not on main).
**Then Mannveer: "add Sales and Filings Coordinator in dashboard also so I see their performance".** Done in S-dashboard (commit
e9b4d59): `teams` row Sales and Filings Coordinator → team Counselor, office Canada (migration 0011, run in the Supabase SQL editor),
role added to `IN_SCOPE_ROLES` in `zoho-sync` (deployed from the Supabase dashboard; deployed code checked byte-for-byte = repo) and
`workers/sync/sync.py`. Their 2 staff rows were set at once (staff list syncs only hourly). Checked live: both under Surrey (Canada) on the
Targets tab, automatic target 40 each (Surrey 200 shared) until Mannveer sets personal targets.
Work done in a clean worktree off `origin/main` – the old unfinished merge on the Mac was not touched.

## Session 23 Dec 2026 (later) – full audit (email repo, dashboard, Supabase, GitHub Actions)
**Asked (Mannveer):** "audit all files and folders, Supabase, dashboard and all the git actions – make sure everything is good."
**Healthy:** every email job of 22–23 Dec started on time from pg_cron and really sent (India staff 11, filing 7 + head, 3 PM 11, Canada 3,
boss, preview, marketing, filing 4 PM / evening); copies sent; 0 failed runs in both repos since 20 Dec; watchdog 46× ok, no heal needed.
Code compiles, YAML valid, root copies = worker/src + runbook, no secrets in files or history, 0 alerts in this repo. Supabase: 22 cron jobs
(claude-back-on off on purpose), 372 ok / 0 failed runs in 48 h, GitHub calls all 204/200, 148 zoho-syncs in 24 h all ok, DB 93 MB.
Security advisor: 0 errors; warnings are by design (is_admin used by RLS, pg_net in public, leaked-password check = paid plan; app_secrets /
worker_state have RLS without policies = closed on purpose). Dashboard: Vercel deploys green, site 200, sync 4 min old.
**Fixed:** S-dashboard 4 Dependabot alerts (postcss via Next) → Next 15.5.31 + npm override postcss 8.5.35, `next build` ok, npm audit 0;
all workflows checkout@v4→v5 and setup-python@v5→v6 (Node 24, removes the Node 20 warning; not v7 – it changes git credentials, self-heal).
**Then Mannveer approved all:** both fixes pushed (this repo 6b211d0, S-dashboard 7174c6d) and tested with dry runs; the Mac folder's old
unfinished merge was cancelled and the folder updated to main (only conflicted preview files were dropped – nothing unique). Secret
scanning for S-dashboard cannot be switched on: the repo is PRIVATE and GitHub offers it free only for public repos (fine – only Mannveer sees it).

## Session 23 Dec 2026 (afternoon IST) – deactivated staff, public dashboard scan, full Zoho copy
**Asked (Mannveer):** when a staff member is deactivated in Zoho, their retained clients must still count in the branch-manager and boss
emails – never taken off the branch total. He made S-dashboard public for a scan (private again afterwards) and wants the dashboard to
have everything from Zoho. Asked what "full access" means → he chose **"Dashboard copies all Zoho"** (read-only; emails keep reading
Zoho directly).
**Done – emails:** runbook 3b – branch totals count deals of every report-role user incl. deactivated (`data.branch_members_all`, Zoho
`AllUsers`); branch report line "Includes N retained this month by former team members". Checked with dry runs on live data (branch and
boss totals now include former staff; branches without former staff unchanged). Names are never written to the public logs or docs.
**Done – dashboard:** migration 0012 (new deal/lead/call/note/task fields, tables contacts + meetings), zoho-sync deployed (checked
byte-for-byte), staff from `AllUsers` (deactivated people now marked), Zoho Sign hourly, website totals keep former staff. Field names
tested first with a dry sync on a branch. Backfill: all modules since 1 Oct, contacts/meetings/notes since 2023. Email and dashboard totals agree.
**Scan of public S-dashboard:** no secrets in files or history; only the publishable Supabase key (public by design) – tested: it reads
nothing; workflows read-only, no pull_request triggers. Safe public or private.

## Session 24 Dec 2026 – Canada attendance in Surrey time
**Asked (Mannveer):** show check-in and check-out in PST for the Canada office staff only.
**Found:** Zoho People sends all times in India time, so Canada emails showed e.g. "9:33 PM – 5:49 AM" instead of 9:03 AM – 5:19 PM. Checked with an
encrypted read-only run (branch `attendance-tz-check`, not on main). The day and the hours were already right.
**Done:** converted for Canada only (runbook 12.1, AGENTS §10). Tested on 75 real person-days: all check-ins AM, all check-outs PM, India unchanged.
Canada dry run clean; Mannveer said yes → live on main 24 Dec 2026, before the next 9:30 AM PT Canada run.
**Then Mannveer said yes to the dashboard too:** S-dashboard Attendance tab + staff page show Canada staff in Surrey time, and the late mark is counted
from the real Surrey check-in (Zoho's own was 1 hour off). Website display only (`apps/web/lib/attendance.ts`), copied Zoho data unchanged.
**Open:** the dashboard AI chat still reads the raw India times for Canada staff (needs a change + redeploy of `ai-chat`).

## Session 29 Dec 2026 – one warning level corrected, correction email sent
**Asked (Mannveer):** withdraw one staff member's latest warning for a personal reason he accepted, and email them (CC branch manager).
**Done:** level in `worker_state.strike_log.json` lowered by one, correction email sent and found in the Sent folder. Names and details are
kept out of this public repo. Method: one-off job on branch `state-check` (not on main), private text in a temporary GitHub secret, since deleted.
**Learned:** a GitHub run can stay "queued" with 0 jobs and cannot be cancelled; start a new one (the sent-log check prevents doubles).

## Session 30 Dec 2026 – team questionnaire website
**Asked (Mannveer):** a one-page questionnaire in a new folder `Questionnaire` for Vercel, company colours: daily report + any problem, questions
in audio, staff answer and press send, and it arrives at mannveer@surreyic.com from the staff member's own Zoho Mail.
**Done:** `Questionnaire/` – 6 spoken questions (Kokoro voice, mp3 files), typed answers saved on the device, Zoho sign-in on send, `api/send.js`
sends from the person's own mailbox (only @surreyic.com / .ca; receiver fixed in code; nothing stored). Subject starts with `[Any problem]` /
`[Help needed]` when they said yes. Tested on the Mac with a fake Zoho only – no real email sent.
**Decision:** he uploads the folder straight to Vercel (vercel.com/drop), not through GitHub.
**Then:** live at https://bossreport-drab.vercel.app. Mannveer: it must never open another email app, only Zoho Mail → the mailto button is removed.
Checked: Zoho's compose link (`mail.zoho.in/zm/#compose`) cannot be pre-filled, so automatic sending uses Zoho sign-in; by hand = copy + open Zoho Mail.
**Open:** he creates the Zoho "Server-based Application" client and puts its 2 keys in Vercel (`Questionnaire/README.md`), then one real test.

## Session 2 Jan 2027 – Filing Evening Summary at 5:15 PM, CC Ratika
**Asked (Mannveer):** send the Filing Evening Summary at 5:15 PM IST (was 5:50 PM), CC the Ludhiana branch manager, starting today.
**Done:** `filing.evening_cc` in settings.yaml, watchdog slot 17:15, `supabase/email_triggers.sql` and AGENTS updated; dry run clean.
Today's 5:15 PM run is started by hand from the Mac (Supabase was signed out in Chrome).
**Open:** the live pg_cron job `email-backup-filing-evening` must be changed to `45 11 * * 1-6` (see Open items).

**Then asked:** all templates must match Zoho exactly; every template in the dashboard Emails tab with a send button (to the team or himself, fresh data).
**Found and fixed:** branch report + 3 PM reminder showed a fixed 0 for missed calls, meetings, due today and follow-ups not yet due; "follow-up tasks
completed" was really scheduled calls; "Everything was completed" was shown although leads / tasks were open; lists were cut before counting;
role list without Sales and Filings Coordinator; preview said 9:44 AM. Every email was built without sending and recounted from raw Zoho rows with separate code.
**Built:** AGENTS §4d (send_now.py, send-now.yml, dashboard panel). Only Mannveer's login can send.

---

## Open items / reminders

| When | What |
|---|---|
| Before Mon 4 Jan 2027, 5:15 PM IST | Supabase signed in → run the `email-backup-filing-evening` line of `supabase/email_triggers.sql` (`45 11 * * 1-6`). Until then the email goes out at 5:50 PM (CC already works). |
| Mon 21 Dec 2026, before 10 AM | Filing target period 11–20 Dec has ended and no new period exists yet – set the next period in dashboard tab **Filing targets** (else only the ₹66,000 daily fallback, no period card). (`filing.live` is already true since 14 Dec.) |
| Any time | Claude.ai email tasks are PAUSED (11 Dec) and GitHub is the main sender. The 14 Dec switch-back was switched off. If Mannveer turns the Claude tasks on again, run PART B of `supabase/claude_off_mode.sql` first. |
| Only if Claude tasks are switched back on | Mannveer uploads the new runbook **and both engine files** (`surrey-daily-email-runbook.md`, `surrey-email-engine.py`, `surrey-email-engine-extra.py` in the repo root = copies of docs/RUNBOOK.md and worker/src/email_engine*.py) to the Claude.ai project, so Claude runs follow 12.8 for the 20 Dec result. |
| Every deadline | If the result should go out at a set time again (12:00 PM on 21 Dec), add the date in `settings.yaml` → `result_day` (runbook 12.9). |
| When a 🛠️ Self-heal email arrives | Read it: ✅ fixed / 🔁 re-run = nothing to do; ⚠️ or 🔑 = needs a look. |
| Every Monday | Check the first run of the week printed `Theme: week … saved` (Kiro motto). |
| Every session (if Claude runs again) | Check Claude.ai runs still write `last_judged` / levels to `worker_state.strike_log.json`. |
| Before 10 Dec 2027 | Renew the GitHub token `github_dispatch_token` in Supabase `app_secrets`, or the on-time starts stop (401 in `email_trigger_status`). |
