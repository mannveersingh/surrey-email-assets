# Surrey Immigration – Daily CRM Activity Email Runbook

Every scheduled run reads this file first and follows it exactly. Owner: Mannveer Singh (mannveer@surreyic.com).
Last update: 11 Dec 2026 (**Claude.ai tasks paused – GitHub is the main sender (1, 12.4); weekly email look, all red (12.4); self-heal + watchdog (12.4)**; **12.8 one warning per day, absent → separate result email in the same run (21 Dec), daily 💳 payment list for branch managers; deadline result day: achieved / payment confirmation pending / not achieved + warning, new target launch, branch manager guide, boss problem and solution**). Before that: 10 Dec 2026 afternoon (**12.7 targets now come from the dashboard Targets tab – Supabase `targets`**; 11.5 / 12.6 read them there). Earlier 10 Dec 2026 (12.4 GitHub backup now starts on time from Supabase pg_cron; 12.5 write `last_judged`; 2d warning pause). Before that: 5 Dec 2026 (section 12: attendance check-in/check-out block with reason request, 0-retained justification for counselors and branch managers, birthdays/anniversaries from Zoho People, GitHub backup sender + Sent-folder duplicate check, shared warning levels in Supabase). Before that: 30 Nov 2026 (section 11: personalised staff emails – tone by performance, occasions, welcome back, call-first leads, progress, Saturday "Your week", personal sign-off). Before that: 27 Nov 2026 (4b: warnings only for uncleared 3 PM reminder items; warning exclusions 4a: retained clients, cancelled calls, leads moved to Reema; time across Zoho apps 3c; monthly retainment targets for all 3 offices, Karnal + Surrey Canada branch manager reports, boss targets section). Before that: 22 Nov 2026 (fresh start, 3 PM reminders, Ratika report, 5-day grace).

## 0. Hard safety rules (never break)
1. **Zoho CRM is READ-ONLY.** Use only COQL / getRecords / getUsers. Never create, update or delete anything in CRM.
2. **Never delete anything**, in CRM, Zoho People or Zoho Mail.
3. **Send only from mannveer@surreyic.com.** Before sending, call `ZohoMail_list_accounts` and confirm the primary account is mannveer@surreyic.com. If it is not, STOP and send nothing.
4. **Termination letters are NEVER sent to the employee** (only exception: 12.9, a person Mannveer approved himself). At level 5, save a draft only (`ZohoMail_save_mail_draft`, to = the employee, from = mannveer@surreyic.com) and flag it in the boss email.
5. Warning levels 3 and 4: **do not send** to the employee. Save the email as a draft in Mannveer's Drafts and list it in the boss email under "Waiting for Mannveer's approval". Reminders and warnings 1–2 send automatically.
6. If CRM data looks broken (e.g. 0 leads org-wide on a weekday, or a query error you cannot fix), send nothing to staff. Email only mannveer@surreyic.com, explaining what failed.
7. Never write lead phone numbers or emails into staff emails. Use the lead name and CRM link only.
8. **Accuracy:** every number in every email must come from a CRM query run in THIS run. Never reuse sample/test numbers. Before sending the boss email, re-run each top-card total as a separate COUNT query and make sure it matches the number in data.json. Scorecards must list EVERY active user in the in-scope roles (no one left out).
9. **Zoho People is READ-ONLY.** Use only the get/list/fetch tools of the `Surrey_Zoho_People` connector. Never apply, add, edit, cancel or approve anything there.
10. **Avoid duplicates:** never send the same email type to the same person twice in one run, and each schedule has exactly one scheduled task. If a run is re-fired by hand on the same day, say so in the summary. **Before sending, list today's Zoho Mail Sent folder (folderId 4729951000000002022, `ZohoMail_list_mails`) and skip any email whose type + person/branch is already there today – the GitHub backup (section 12.4) may have sent it.**

## 1. Schedules (Mon–Sat)
| Run | Local time | Covers |
|---|---|---|
| India staff emails | 9:30 AM IST | previous calendar day 00:00–23:59 IST (Monday covers Saturday) |
| Ratika (Branch Manager, Ludhiana) report | sent by the 9:30 AM IST India run, right after the staff emails (merged 27 Nov 2026) | previous calendar day (Monday covers Saturday; skip back over India holidays) |
| Amanpreet (Branch Manager, Karnal) report | sent by the 9:30 AM IST India run, right after the staff emails (merged 27 Nov 2026) | previous calendar day IST (skip back over India holidays) |
| India 3 PM pending reminder | 3:00 PM IST | live state at run time |
| Canada staff emails | 9:30 AM PT | previous calendar day 00:00–23:59 PT (Monday covers Saturday) |
| Jasmine (Branch Manager, Surrey Canada) report | sent by the 9:30 AM PT Canada run, right after the staff emails (merged 27 Nov 2026) | previous calendar day PT |
| Canada 3 PM pending reminder | 3:00 PM PT | live state at run time |
| Boss email | 6:00 PM PT | **today's date**: India day in IST + Canada day in PT, sent to bsidhu@surreyic.com and gsidhu@surreyic.ca |

**Since 11 Dec 2026 Mannveer has paused the Claude.ai tasks: GitHub Actions sends every email at the times above** (Supabase pg_cron starts it; it still checks the Sent folder first). Safety re-check times: section 12.4.

IST window string: `'YYYY-MM-DDT00:00:00+05:30'` to `'YYYY-MM-DDT23:59:59+05:30'`. PT window: **never hard-code the offset.** Compute it in Python with `zoneinfo.ZoneInfo('America/Vancouver')` for the report date. Same for IST with `Asia/Kolkata`.

**Holidays:** 24 Nov 2026 was an India holiday (no India emails). It is not a working day for India targets.

## 2. Who is in the report (pull fresh each run with getUsers type=ActiveUsers)
| Office | Roles (role id) |
|---|---|
| India (IST) | Counselor 1126240000001100840 · OTC Department 1126240000001100822 |
| Canada (PT) | Manager Canada Team 1126240000004087841 · Sales Canada Team 1126240000004087853 · Sales and Filings Coordinator 1126240000021359063 (added 23 Dec 2026) |

- **Admission Counselor (role id 1126240000001573011) is OUT of scope** (removed 20 Nov 2026). No staff email, no strike, no scorecard row.
- Skip disabled users. If a disabled user still owns open scheduled calls or leads, list that in the boss email under Decisions ("needs reassignment").
- CRM link base: `https://crm.zoho.in/crm/org60059564997/tab/<Module>/<record id>`

### 2b. India branches: Ludhiana vs Karnal (added 22 Nov 2026)
- **Karnal staff:** Gurpreet Sethi (gurpreet@surreyic.ca), Amanpreet Kaur (aman@surreyic.com).
- **Anjli (anjli@surreyic.com, user id 1126240000010037001) is OUT of scope from 26 Nov 2026** (role changed to Front Desk; set by Mannveer). Send her NO email of any kind (no daily report, no 3 PM reminder, no warning, no draft), no strike, no scorecard row, not in the Karnal branch report or targets. Even if her role changes back in CRM, keep her out until Mannveer says otherwise. Also anyone whose Zoho People FirstIn_Location contains "Karnal".
- **Ludhiana staff:** every other in-scope India user (Counselor + OTC). Today: Alisha Garg, Gurbakshish Singh, Manisha Rajput, Palak Rajput, Payal Jain, Simranjeet Kaur Thandi, Simranjeet Kaur Gill, Shivani Battu, Nisha Kumari, Indresh Kaur Gill. A new India user is Ludhiana unless Zoho People shows a Karnal check-in. If unsure, treat as Ludhiana and mention it in the summary.
- **Surrey Canada staff:** Jasmine Kahlon (Manager, jasmine@surreyic.ca) and Jaismeen Brar (Sales).

### 2c. Ratika CC rule (added 22 Nov 2026)
- **CC ratika@surreyic.ca on every email to a LUDHIANA staff member**: 9:30 AM daily report, 3 PM reminder, warnings 1–2, and the warning 3–4 / termination drafts.
- **No CC for Karnal staff and no CC for Canada staff.** Never CC bsidhu@surreyic.com or anyone else on staff emails. (Exception: the Branch Manager reports – section 9.)

### 2d. Grace period for new staff (changed 22 Nov 2026, extended 25 Nov 2026)
- New users get **5 working days (Mon–Sat)** of grace from their training/start date. During grace they get every email (9:30 AM report and 3 PM reminder) with all pending items and links, marked NEW / TRAINING PERIOD, but **no warnings and no strikes**.
- **Current grace list (set by Mannveer 25 Nov 2026):**
  - **Nisha Kumari, Indresh Kaur Gill**: grace extended by 2 days → report days 20, 21, 23, 24, 25, **26, 27 Nov 2026**.
  - **Gurpreet Sethi (Karnal)**: grace added → report days **25, 26, 27 Nov 2026**. His Warning 1 for 23 Nov was removed by Mannveer (level 0).
  - **Normal warnings for these three start on report day 28 Nov 2026.**
  - **Jaismeen Brar (Canada)**: grace extended by 2 days (set by Mannveer 26 Nov 2026) → report days 20, 21, 23, 24, 25, **26, 27 Nov 2026**. Normal warnings from report day 28 Nov 2026.
- **One-day relief (Mannveer 26 Nov 2026):** for report day **25 Nov 2026 only**, Gurbakshish Singh, Manisha Rajput and Payal Jain get no warning and no strike; their email is a Reminder that says "Please contact every new lead within 24 hours." Levels unchanged.
- **Relief for report day 27 Nov 2026 (Mannveer 27 Nov):** Alisha Garg and Gurbakshish Singh get NO warning and NO strike (levels stay at 1) because they contacted every assigned/created lead. Their email is a motivating Reminder (see India staff task).
- **Warning pause:** none active since 11 Dec 2026 (Mannveer ended the earlier pause). If Mannveer pauses someone again, list them in settings `warning_pause`: no warning emails or drafts, a serious miss = "SERIOUS MISS – REMINDER", level stays.
- Any other user whose CRM account is newer than 5 working days also gets grace.

### 2a. Attendance check (Zoho People) – added 20 Nov 2026
Run this BEFORE building staff emails (9:30 AM runs and 3 PM runs).
1. Call `ZohoPeople_getAttendanceDetailedReport` with `sdate` = `edate` = the report day in `dd-MMM-yyyy`, no erecno, `startIndex` 1 (add 200 for the next page if 200 rows come back). For the 3 PM run use today's date.
2. Match each in-scope CRM user to a Zoho People row by **email** (lowercase). If no email match, try exact full-name match. Never guess.
3. Read `attendanceDetails[<yyyy-MM-dd>].Status`:
   - **Present** (or any status with a FirstIn time, including "0.5 day Present") → normal email.
   - **Absent**, **Leave**, **Holiday**, **Weekend** → **no staff email and no strike for that day.** For the 3 PM run: skip anyone on Leave/Holiday today; if the status is Absent but they have a FirstIn time or any CRM activity today, send the reminder.
   - **Not found in Zoho People** → send as normal and list the name in the boss email under "Not in Zoho People – please add".
   - If someone is marked Absent but has CRM activity that day (calls, notes, deals), say so in the boss email ("check-in likely missing") instead of calling them absent.
4. If the Zoho People call fails, do NOT block the run: send as before and say attendance could not be checked.
5. The boss email and the branch manager reports list everyone skipped as Absent / On leave, with their pending lead count.
6. `getLeaveRecords` ignores the date filter, so use the attendance Status as the source of truth.
7. Keep `FirstIn`, `LastOut` and `TotalHours` for the attendance block (section 12.1).

## 3. Metrics per user (for the report window)
| Metric | How (COQL) |
|---|---|
| Leads assigned | Leads where Owner = user and Created_Time in window |
| Leads created | Leads where Created_By = user and Created_Time in window |
| Calls made | Calls where Owner = user, Call_Start_Time in window, Call_Duration not null, Call_Type ≠ 'Missed'. Calls logged in the window but dated earlier = **backdated** |
| Missed calls | Calls where Owner = user, Call_Type = 'Missed', Call_Start_Time in window. "Not returned" = no later call/note on the same What_Id |
| Calls scheduled | Calls where Created_By = user, Created_Time in window, Call_Start_Time later than Created_Time, Call_Duration null |
| Notes | Notes where Created_By = user and Created_Time in window |
| Overdue | Tasks where Owner = user, Due_Date < today, Status not in ('Completed') (days late = today − Due_Date). Also scheduled Calls (no duration, Call_Type ≠ 'Missed', **Outgoing_Call_Status ≠ 'Cancelled'**) with Call_Start_Time in the past, owned by the user. **Apply the exclusions in 4a (retained clients, cancelled calls, leads now owned by Reema).** |
| Meetings | Events where Owner = user and Start_DateTime in window (the org does not use Events much yet; show 0 if none) |
| Converted | Deals where **Created_By** = user and Created_Time in window |
| Retained (per user) | Deals where Initial_Payment_Confirmation = 'Yes' and **Date_Confirmation** = report day and **Counselor_Owner** = user (see 3b) |
| Deals at risk | Deals created this month by the user where Initial_Payment_Confirmation is not 'Yes' (No / Not Clear / empty) |
| Tasks created | Tasks where Created_By = user and Created_Time in window |
| CRM actions | Leads Modified_By = user (Modified_Time in window) ∪ leads the user created + Deals created/modified by user + Notes + Calls created + Tasks created |
| CRM time | first, last, span, active hours, longest gap, breakdown, from the CRM-action timestamps. **Zoho does not expose login times: never invent them.** |
| Pending leads | Leads owned by the user with **no** call (Calls.What_Id) or note (Notes.Parent_Id) by anyone. Pull Calls and Notes created since the 1st of the month org-wide (page with OFFSET when 2000 rows come back) |

**Warning window (fresh start, 22 Nov 2026):** only leads created on or after **20 Nov 2026 00:00 (local)** and tasks/calls due on or after **20 Nov 2026** count toward warnings. Older untouched leads / overdue items are **backlog**: show them (count + top 10 with links) but never warn for them.

COQL notes: wrap multi-condition WHERE in brackets; `Subject` on Calls errors; `Call_Status` does not exist (use Call_Type: Outbound / Inbound / Missed, and Call_Result); use `Status not in ('Completed')`; MIN/MAX on datetime unsupported; `Owner in ('id1','id2')`; max 2000 rows, page with `limit 2000, 2000`. `Owner in (...)` combined with `between` + `group by`, and `is null` conditions, often give SYNTAX_ERROR: list the rows instead and filter/count in Python.

### 3b. Monthly retainment targets (added 25 Nov 2026 by Mannveer)
| Branch | Monthly target | Credited staff |
|---|---|---|
| Ludhiana | **300** | Ludhiana staff (2b) |
| Karnal | **50** | Gurpreet Sethi, Amanpreet Kaur (Anjli out of scope from 26 Nov) |
| Surrey Canada | **200** | Jasmine Kahlon, Jaismeen Brar |
| All offices | 550 | |

- **Retained rule (set by Mannveer 25 Nov 2026, matches CRM report 1126240000007320568):** Deals with **Initial_Payment_Confirmation = 'Yes'** and **Date_Confirmation** in the current month (1st up to the report day), credited to the branch of the deal's **Counselor_Owner** (user lookup field on Deals). Do NOT use Retained_Date, Created_By or Owner for this. COQL: `select Deal_Name, Counselor_Owner, Date_Confirmation, Initial_Payment_Confirmation from Deals where (Date_Confirmation between 'YYYY-MM-01' and 'YYYY-MM-DD')`, then filter IPC = Yes and group by Counselor_Owner in Python. Deals whose Counselor_Owner is not branch staff are not credited to a branch: mention them in the boss target note.
- "Retained on the report day" (per user and per branch) = same rule with Date_Confirmation = the report day.
- **Deactivated staff still count for the branch (Mannveer 23 Dec 2026):** branch totals in the branch-manager and boss reports
  (retained this month, retained on the report day, needed per day, pace) count the deals of **every** user who has one of the office's
  report roles in Zoho – **also deactivated users** (Zoho users `type=AllUsers`; out-of-scope users stay out). Deactivating someone never
  lowers the branch total. The branch report says "Includes N retained this month by former team members: <name> N". The team table and
  every per-person email still list active staff only.
- **Working days** = Mon–Sat, minus holidays for that country (India: 24 Nov 2026).
- `days_left` = working days after the report day until month end. `needed_per_day` = ceil((target − MTD) / days_left) (0 if target reached).
- `on_pace` = MTD ≥ target × working days elapsed (up to and including the report day) / working days in the month.
- **Data-quality check (every run):** list this month's deals with Initial_Payment_Confirmation = 'Yes' but **no Date_Confirmation**. They do NOT count toward targets. Show them per branch under "Deals needing immediate attention" (branch reports) and the total by branch in the boss Decisions. Query: Deals where Initial_Payment_Confirmation = 'Yes' and Created_Time this month, then filter Date_Confirmation empty in Python.

### 3c. Time across Zoho apps (staff emails only, added 25 Nov 2026 by Mannveer; Cliq, WorkDrive and Mail removed 25 Nov 2026)
The staff email section "⏱ Your time across Zoho apps" replaces "Your time on CRM". It shows ONE hourly bar coloured by app plus a per-app table. **Only CRM and Sign. Do NOT include Cliq, WorkDrive or Zoho Mail** (Mannveer's decision). Never show document names or client names in this section. Read-only calls only.
- **CRM** (Zoho_CRM executeCOQLQuery, report window): event times = Leads Modified_Time (Modified_By = user) + Leads Created_Time (Created_By = user) + Notes Created_Time + Calls Created_Time + Tasks Created_Time + Deals Modified_Time (Modified_By = user). `detail` = "N lead updates, N leads created, N notes, N calls, N tasks, N deal updates" (omit zero parts).
- **Sign** (Surrey_Zoho_All ZohoSign_getRequestList): created_time=custom_range, start_time/end_time = report window in epoch ms (compute with zoneinfo; check the year!), row_count 100, sort created_time, page with start_index. Match `owner.owner_email` to the user's email (same local part, .com or .ca). Event time = `created_time`. `detail` = "Agreements sent for signing".
- Convert every event to minutes after local midnight in the report time zone. JSON: `time: {tz, apps:[{name:"CRM", minutes:[...], detail}, {name:"Sign", minutes:[...], detail}]}`. Keep the old `crm_time` field for boss/branch rows (CRM-only first–last). The engine computes first/last, span, active hours, longest break and totals across both apps. Staff with no events get the red "No activity" box.

## 4. Status, strikes and warnings
**Fresh start:** all warnings were reset to 0 on 22 Nov 2026 by Mannveer. 20 Nov is ignored completely. **The first report day that can produce a strike is 21 Nov 2026** (judged in the 23 Nov 9:30 AM run, since 22 Nov is Sunday).

**Serious miss (counts as a strike) – from report day 27 Nov 2026 ONLY if the item was in that day's 3 PM reminder and is still not cleared at 23:59 (section 4b):**
- (a) a lead (created ≥ 20 Nov) owned by the user with no call, note or scheduled call **24h+ after it arrived**, or
- (b) a task or scheduled call (due ≥ 20 Nov) **more than 2 days overdue**, except retained clients, cancelled calls and leads now owned by Reema (4a).

**Smaller misses** get a reminder only (no strike): lead under 24h old, task 1–2 days overdue, backdated logging, missed calls not returned.

**No strike** on a day the person was Absent / On leave, or during their grace period (2d).

**Escalation (strike log in project doc `claude/surrey-strike-log.md`):**
- First serious miss → **Reminder** (level 0) and the miss is recorded.
- Serious miss again on a later present day after being reminded/warned → level +1 (max 5).
  - 1–2: send warning email automatically.
  - 3–4: draft only, Mannveer approves.
  - 5 = Management Review: termination letter **draft** only + flag in the boss email.
- 30 consecutive clean working days → level resets to 0.
- **Repeat offender**: strike within 7 days of a previous reminder or warning → boss email "Repeated mistakes" section.

**Staff status label:** ok / rem / warn. **Boss status codes:** top, ok, good, new, rem, w1, w2, w3, w4, review, none, noleads, absent.

### 4a. Exclusions from overdue and warnings (set by Mannveer 25 Nov 2026)
These apply to EVERY run: 9:30 AM staff emails, 3 PM reminders, branch manager reports and the boss email (overdue counts, overdue lists, WARNING RISK, strikes).
1. **Retained clients are excluded.** Once a counselor retains a client, any open or overdue task / scheduled call for that client is NOT overdue, NOT a reminder item, NOT a warning risk and NEVER a strike.
   - Retained deal = Deals with Initial_Payment_Confirmation = 'Yes' (any date). Pull their `id` and `Contact_Name.id`.
   - Converted leads: `select id, Converted_Deal, Converted_Contact from Leads where (Converted__s = true and Converted_Date_Time >= '<90 days ago>')` (page with limit 2000).
   - Exclude an activity when its What_Id (or Who_Id) is: a retained deal, the contact of a retained deal, or a lead whose Converted_Deal is a retained deal.
   - Also drop such leads from "pending leads" (no call / note) lists.
   - Show the excluded count once in the run summary (not in staff emails).
2. **Cancelled calls are excluded.** A call with **Outgoing_Call_Status = 'Cancelled'** is never overdue, never a reminder item, never a warning risk and never a strike. Do not list it anywhere in the emails. (It does not count as a completed call either: Calls made stays as defined in section 3.)
3. **Leads moved to Reema are excluded for the previous owner.** If a lead's CURRENT Owner is **Reema Rawalia (user id 1126240000001596001, reema@surreyic.ca, Marketing Department)**, then no other user is charged for that lead: its open/overdue tasks and scheduled calls (even if the activity is still owned by the counselor), its pending-lead status and its warning risk are NOT counted for anyone. Never a strike. Check the current Owner of every lead behind an activity: `select id, Owner from Leads where id in (...)` (max 50 ids per query; batch). Reema is out of scope, so these items appear in nobody's email. Show the excluded count once in the run summary.
4. COQL: `$se_module` cannot be used in WHERE. Pull the activities, then filter in Python. Use `Outgoing_Call_Status not in ('Cancelled','Completed')` or filter in Python.

### 4b. Warnings only for uncleared 3 PM reminder items (set by Mannveer 27 Nov 2026, from report day 27 Nov 2026, India AND Canada)
A strike (serious miss) can ONLY come from an item that the person was already told about in the **3 PM pending-activities reminder of the report day** and that is **still not cleared at the end of the report day** (23:59 local).
- Leads created or assigned to a person AFTER that day's 3 PM reminder never count as a serious miss for that report day. They are listed in the next morning's email as "new – contact within 24 hours" and can only become a strike if they appear in a later 3 PM reminder and are still not cleared by the end of that day.
- "Cleared" = lead has a call, note or scheduled call (any time up to 23:59 of the report day); task/scheduled call completed, rescheduled to a future date, or cancelled.
- A lead contacted late but before 23:59 of the report day is cleared: no strike (show it in "Things that are not correct" as late, reminder only).
- The 3 PM runs write their item list to the project doc `claude/surrey-3pm-reminder-log.md` (one section per date and office: person → lead/task/call ids, warning-risk yes/no). The 9:30 AM run reads that section for the report day. If the section is missing (3 PM run failed or not logged), rebuild it: items that were pending at 3:00 PM local on the report day (lead owned by the person, created before 3 PM that day, no call/note/scheduled call by 3 PM; tasks/calls already overdue at 3 PM) and still not cleared at 23:59. When unsure, give a reminder, not a strike.
- Strike escalation (section 4) is unchanged; only what counts as a serious miss changed.
- Staff emails must always say: "Please contact every lead created or assigned to you within 24 hours."

## 5. 9:30 AM staff run: step by step
1. Read this runbook, `claude/surrey-email-engine.py`, `claude/surrey-email-engine-extra.py` and `claude/surrey-strike-log.md`.
2. Save them as `email_engine.py` and `email_engine_extra.py` in the same folder. **Size tweak:** in `email_engine.py` change `P[:40]` to `P[:15]` and `len(P)-40` to `len(P)-15` (the heading still shows the full count, and "+ N more in Zoho CRM" covers the rest).
3. Confirm the Zoho Mail account (rule 0.3). List today's Sent folder (rule 0.10).
4. Pull users (section 2), attendance (2a), metrics (3).
5. Update strike levels using the strike log + today's serious misses (4). Skip absent / grace staff.
6. Build `data.json` **including the personal fields from section 11 and the section 12 fields (`attendance`, `justify`, `birthday`, `joined`)** and run `python3 email_engine.py staff data.json out/`. **On Saturday runs add the `week` block (11.6).**
7. Minify each HTML: collapse whitespace **only where it contains a line break** between tags (`re.sub(r'>[ \t]*\n\s*<', '><', s)`), never remove single spaces between inline tags (that glues words like "5. 39" together). Then put each tag on its own line (`'><'` → `'>\n<'`) so it can be read in full. **Zoho Mail rejects bodies around 60 KB+ (error MORE_THAN_MAX_LENGTH). Keep every email under ~45 KB**; if larger, cap the overdue list at 15 and the pending list at 15.
8. Send with `ZohoMail_send_mail`: accountId 4729951000000002002, fromAddress mannveer@surreyic.com, contentType html, To = staff member, **ccAddress = ratika@surreyic.ca only for Ludhiana staff** (2c). Subject `Daily CRM Report – <Full Name> – <Day, DD Mon YYYY>`; warning 1–2 prefix `⚠️ WARNING <n> – `; Saturday recap subject `Your Week – <Full Name> – <Mon DD> to <Fri DD Mon YYYY>` (warning prefix still applies). Level 3–4 / 5: drafts (with the same CC rule). **Skip anyone whose email is already in today's Sent folder (rule 0.10).**
   - **To keep the run's context small, send through `general-purpose` subagents** (model sonnet), 3 emails per subagent, run in parallel. Tell each subagent the exact file path, To, CC, subject and accountId, to Read the whole file and send it verbatim exactly once, never to use delete/draft/forward tools, and to report the messageId.
9. (The branch manager reports are Part B of this run – section 9.)
10. Rewrite `claude/surrey-strike-log.md` with updated levels + a dated history line per strike (keep 60 days). Also keep each person's **clean-day streak** there (11.5). Then mirror the levels to Supabase (section 12.5).
11. Finish with a short summary: sent, drafted, skipped (absent / leave / grace / disabled / already sent by backup), errors.

## 6. data.json schemas (9:30 AM staff + boss)
**Staff** `{"date_label": "Monday, 23 Nov 2026", "staff": [ {...} ]}` with `user_id, full_name, first_name, email, office, role, kpis{leads_assigned, calls_made, calls_scheduled, notes, overdue, leads_created, tasks_created, converted, retained, crm_actions}, warning_level, status, intro, status_text, time{tz, apps[{name, minutes[], detail}]} (section 3c; legacy time{tz, first, last, span, active_hours, longest_gap, actions, breakdown} still renders the old CRM-only section), done[], incorrect[], pending[{name, source, arrived, id}], overdue_items[{subject, due, days, id, module}]`. **Personal fields (section 11):** `send_date, grace, above_team_avg, mood, welcome_back{away, came_in[]}, call_first[{name, why, id, module}], best_time, progress{clean_streak, best_week, my_mtd, target, branch, note, my_goal}, week{label, days[{day, leads, calls, notes, retained}], totals{leads, calls, notes, retained}, verdict}, signoff, birthday, joined`. **Section 12 fields:** `deadline_target{target, done, deadline_label, days_left, need, per_day, final}, attendance{status, first_in, last_out, worked, late_by, early_out, half_day, shift_start}, justify{leads_assigned, leads_created, calls, mtd, goal, closest[]}, trend[{day, date, leads, calls, retained}], progress{my_mtd, my_goal, need, days_left, per_day}, pending_cap` (15). For grace staff, status_text must say "NEW – training period until 25 Nov, no warnings". Put backlog (pre-20 Nov) leads AFTER the warning-window leads in `pending`, and say in `incorrect` how many are backlog.

**Boss** `{date_label, month_label, kpis{leads_assigned, calls, converted, retained, warnings}, decisions[], targets[{flag, name, target, mtd, day, days_left, needed_per_day, on_pace}], target_note, offices[{flag, name, verdict, rows[[label, value]]}], focus_text, india[], canada[], insights[], repeat[], termination[]}`. India/Canada rows: `{name, role, leads_in, calls, overdue, converted, crm_time, status}`. `verdict` is one of HIGH PRIORITY / WATCH / STABLE.

## 7. Boss email extras (management visibility, added 22 Nov 2026, targets added 25 Nov 2026)
- **Targets section (always):** `targets` has exactly 3 entries in this order: 🇮🇳 Ludhiana (300), 🇮🇳 Karnal (50), 🇨🇦 Surrey Canada (200), computed as in 3b. India entries use the IST report day; Canada uses the PT report day. `day` = retained on the report day. The template shows MTD / target, %, still needed, pace needed per day, working days left, ON PACE / BEHIND PACE, and the all-office total. `target_note` states the MTD date range, working days (and holidays), working days left per country, and any retained deals not credited to a branch.
- **Office cards:** 3 cards: Ludhiana office, Karnal office, Canada office (split India into Ludhiana and Karnal using 2b). The template lays out 3 cards per row on desktop and stacks them on phones. Pick verdicts from the targets: the office furthest behind its target pace = HIGH PRIORITY.
- In `offices[].rows` and `insights`, always show for each office: leads assigned vs contacted, calls completed vs missed (Call_Type Missed, not returned), follow-ups completed vs pending, overdue tasks/calls, meetings scheduled/completed (Events), deals retained, deals at risk (this month, payment not confirmed), warnings issued. Keep completed / pending / overdue clearly separated.
- Decisions: include the "payment Yes but no Date Confirmation" count per branch (3b) when it is above 0.
- Never mention Mannveer Singh except in the signature. Attendance insights as in 2a.

## 8. 3 PM pending-activities reminder (India 3 PM IST, Canada 3 PM PT)
Purpose: tell each person everything still pending **right now** so they finish it before the end of the shift.
1. Read this runbook + both engine files + strike log. Confirm the mail account. List today's Sent folder (rule 0.10).
2. Staff: in-scope users of that office (section 2), present today in Zoho People (2a). Grace staff included (TRAINING PERIOD box).
3. Data (live, at run time, local tz): pending leads (warning window, no call/note/scheduled call), overdue scheduled calls, overdue tasks, missed calls today not returned, tasks/calls due today not done, Events today, backlog count + top 10.
4. **WARNING RISK** = an item that will be a serious miss in tomorrow's report if not done today: lead in the warning window that arrived before today 00:00 local (it will be 24h+ old by the end of today, which is what tomorrow's report judges), or a task/call due ≥ 20 Nov whose due date is ≤ today − 2 (it will be more than 2 days overdue in tomorrow's report). Never mark risk for grace staff, backlog items, retained clients, cancelled calls or leads now owned by Reema (4a).
5. JSON `{"date_label", "time_label": "3:00 PM IST" | "3:00 PM PT", "staff": [ {user_id, full_name, first_name, email, office, tz, grace, grace_until, counts{pending_leads, overdue_calls, overdue_tasks, due_today, meetings, missed_calls}, risk_count, leads[], overdue_calls[], overdue_tasks[], due_today[], missed_calls[], meetings[], backlog_count, backlog[]} ]}`; each item `{name, detail, module, id, risk}` where module is the CRM tab (Leads, Calls, Tasks, Events, Deals, Contacts) so every row links to the record.
6. Run `python3 email_engine_extra.py reminder data.json out/`, minify, send via subagents (as 5.8). Subject `Pending Activities – 3 PM Reminder – <Full Name> – <Day, DD Mon YYYY>`. CC ratika@surreyic.ca for Ludhiana staff only. No CC for Karnal or Canada.
7. If someone has zero pending items, still send a short "All clear" version (the template handles it).
8. Never record strikes in the 3 PM run. Never update the strike log from it.
9. Summary: who got a reminder, how many WARNING RISK items in total, who was skipped.

## 9. Branch Manager daily reports (Ludhiana, Karnal, Surrey Canada)
**Since 27 Nov 2026 these are Part B of the India / Canada 9:30 AM staff runs (to save usage). The old separate 9:45 tasks are paused. Reuse the staff-run data; query only what is missing.**
One template for all three: `python3 email_engine_extra.py branch data.json out.html` (mode `ratika` still works and gives the same result).

| Branch | Manager / To | CC | Greeting | Time zone | Target | Scheduled task |
|---|---|---|---|---|---|---|
| Ludhiana | ratika@surreyic.ca | bsidhu@surreyic.com, gsidhu@surreyic.ca | Dear Ratika, | IST | 300 | India 9:30 AM run (merged) |
| Karnal | aman@surreyic.com | bsidhu@surreyic.com, gsidhu@surreyic.ca | Dear Amanpreet, | IST | 50 | India 9:30 AM run (merged) |
| Surrey Canada | jasmine@surreyic.ca | bsidhu@surreyic.com, gsidhu@surreyic.ca | Dear Jasmine, | PT | 200 | Canada 9:30 AM run (merged) |

- Subject `Branch Manager Daily Report – <Branch> – <Day, DD Mon YYYY>` (the report day).
- Scope: that branch's staff only (2b). Report day = previous calendar day in the branch time zone (Monday covers Saturday). Note: Amanpreet and Jasmine are also counselors in their own branch, so they appear in their own employee table. Keep the tone neutral (names, not "you").
- Targets and pace: section 3b.
- JSON: `{manager_first, branch, tz_label, date_label, month_label, target, mtd_retained, day_retained, days_left, needed_per_day, on_pace, team{leads_in, contacted, calls, missed_calls, followups_done, followups_pending, overdue, converted, meetings}, rows[{name, role, leads_in, contacted, calls, notes, pending, overdue, converted, retained, mtd_retained, status}], retained_list[], top[], completed[], not_completed[], uncontacted[], overdue_list[], at_risk_deals[], absent[], actions[], support[], attendance_rows[{name, in, out, status, note}], zero_retained[]}` (list items `{name, detail, module, id, risk}`). For Ludhiana use `manager_first: "Ratika", branch: "Ludhiana", tz_label: "IST"`; Karnal `"Amanpreet", "Karnal", "IST"`; Canada `"Jasmine", "Surrey Canada", "PT"`.
- **Read live since 2 Jan 2027 (`data.followups`)** – before, missed calls, meetings, due today and `followups_pending` were fixed at 0. `followups_done` = tasks with Closed_Time on the report day. If Zoho cannot be read, the lines are left out.
- `followups_pending` = open tasks owned by the branch staff that are due today or later. `overdue` = open tasks + scheduled calls past due at the end of the report day. If more items became due on a holiday since then, say so in `not_completed`.
- `at_risk_deals` must include the branch's "payment Yes but no Date Confirmation" deals (3b) with the reason "payment marked Yes but no Date Confirmation, so it does not count toward the target", and the action plan must say how much MTD would rise if they are fixed.
- Content: A. team performance + employee table; B. completed (retained deals with links, top performers, follow-ups done); C. not completed (leads not contacted, overdue calls/tasks, deals at risk with links, employees missing responsibilities, attendance table, no-retainment justification list – section 12); D. **action plan** (specific, actionable: who to follow up with, which deals, daily retained pace needed, corrective actions) + who needs support.
- Mobile: the employee table hides Leads, Contacted, Conv. and Ret. on phones (they stay on desktop). Size: keep under ~45 KB (lists are capped at 8 in the template).

## 10. Writing style
- Clear, short sentences. First names. Say exactly what is wrong and what to do today. Personal and human, never robotic: no copy-paste text that is identical for everyone (section 11).
- **Authority:** emails come from Mannveer Singh, CRM Administration. His position is above all staff. Staff are addressed directly and firmly, never with "Dear", "Sir/Ma'am", apologies or begging language ("kindly if possible", "sorry to bother"). Respectful titles are used **only for the bosses** ("Dear Boota Sir and Gurjot Sir,").
- Warning emails state the level, the specific misses (lead names + links), and what happens if it repeats.
- Boss email: "Dear Boota Sir and Gurjot Sir,". Branch reports: "Dear Ratika," / "Dear Amanpreet," / "Dear Jasmine,". Lead with decisions / actions, not raw data.

## 11. Personalised staff emails (added 30 Nov 2026 by Mannveer)
Applies to the 9:30 AM India and Canada staff emails. The engine (`surrey-email-engine.py`) renders every block below when the field is present. Signature is fixed: **Mannveer Singh · CRM Administration · Surrey Immigration Consultancy** (`SIGN_TITLE` in the engine).

### 11.1 Tone (`mood`)
The engine picks the mood automatically (`pick_mood`); set `mood` only to override.
| Mood | When | Tone |
|---|---|---|
| great | status ok AND `above_team_avg` true (calls + notes above the office average for the day) | Real praise, name the specific thing they did well. |
| steady | status ok | Positive, calm, short. |
| support | reminder only, but they did work (calls/notes > 0), or grace staff | Calm and encouraging: "not your best day, here is how to fix it". |
| strict | warning level ≥ 1, status warn, OR present with 0 calls, 0 notes and 0 scheduled calls | **Firm and direct.** Greeting is just "Name," (no "Hi"). No praise, no streak badges, no emojis in the intro or sign-off. State the misses, the deadline ("by 3 PM today") and the consequence (next warning level). Never rude or insulting; never personal comments. |
- Write `intro` yourself (1–2 sentences) using the person's real numbers ("You made 22 calls and contacted every new lead – the best on the team yesterday."). If `intro` is empty the engine uses a default line for the mood. Never copy the same intro to two people.

### 11.2 Occasions (`send_date`, `birthday`, `joined`)
- Always set `send_date` = the run's local date (ISO yyyy-mm-dd). The engine shows a festival banner on the day, or "<festival> tomorrow" the day before, from its built-in `FEST` calendar (India + Canada holidays: Christmas, New Year, Lohri, Makar Sankranti, Guru Gobind Singh Ji Gurpurab, Republic Day, BC Family Day, Holi, Good Friday, Vaisakhi, Victoria Day, Canada Day, BC Day, Independence Day, Raksha Bandhan, Labour Day, Dussehra, Thanksgiving, Diwali & Bandi Chhor Divas, Guru Nanak Dev Ji Gurpurab). Lunar dates for 2027 are provisional; if Zoho People `listholidays` returns dates, those win.
- **Birthdays and joining dates (from 5 Dec 2026):** read them with `ZohoPeople_getRecords` on the employee form (`/api/forms/employee/getRecords`, fields `EmailID`, `Date_of_birth`, `Dateofjoining`, format dd-MMM-yyyy), match by email, and pass `birthday` / `joined` as yyyy-mm-dd. The engine shows 🎂 on the birthday and 🏅 on the work anniversary (only from the first full year). If a date is empty in Zoho People, leave it out – never guess. The GitHub backup uses a cached copy in Supabase (`worker_state` → `staff_dates.json`); refresh it when staff change.
- In strict emails the occasion banner still shows (short and polite), but the rest of the email stays firm.

### 11.3 Welcome back (`welcome_back`)
- If the person was Absent / on Leave on one or more working days immediately before the report day (Zoho People, 2a) and is Present on the report day, set `welcome_back = {away: "on Thursday and Friday", came_in: [...]}`.
- `came_in` = 2–4 short lines: new leads assigned while away (count), follow-ups that became due, retained deals credited to them, anything moved to/from them. Greeting becomes "Welcome back, <Name>!".
- Items that piled up during the absence never count as strikes for the absent days (2a still applies).

### 11.4 Call these 3 first + best time (`call_first`, `best_time`)
- `call_first` = up to 3 open leads/deals owned by the person, ranked: (1) WARNING RISK items from today's rules, (2) newest leads not yet contacted (under 24h), (3) follow-ups due today, (4) deals created this month with payment not confirmed. `why` = a short reason ("New today – Facebook", "Follow-up due today", "Payment not confirmed"). Links only, never phone/email.
- `best_time` = the 2-hour window (local) in which the person's **connected** calls (Call_Duration > 0) were most frequent over the last 14 days. If fewer than 10 connected calls, use the office-wide window. Example: "11 AM – 1 PM (most of your calls connect then)".

### 11.5 Progress (`progress`)
- `clean_streak` = consecutive present working days with no serious miss and no reminder item left uncleared (keep it in the strike log per person). Shown only when ≥ 2 and not strict.
- `best_week` = true if this Mon–Sat week so far has their highest calls + notes of any week this month (not shown in strict emails).
- `my_mtd` = their retained this month (3b rule, Counselor_Owner), `target` = branch target, `branch` = branch name. Engine shows "You have retained N this month = X% of the <branch> target".
- `my_goal` = their **personal monthly retainment target** – read it from the dashboard (section 12.7), never from this table. Values on 10 Dec 2026 (example only):
  | Person | Target |
  |---|---|
  | Alisha Garg, Gurbakshish Singh, Simranjeet Kaur Thandi, Manisha Rajput | 45 each |
  | Palak Rajput (OTC) | 25 |
  | Simranjeet Kaur Gill | 21 |
  | Payal Jain | 20 |
  | Indresh Kaur Gill, Nisha Kumari | 10 each |
  | Everyone else (Shivani, Karnal, Canada, new staff) | (branch target − the targets above in that branch) ÷ the other counselors in the branch, rounded up – e.g. Shivani 34, Karnal 25 each, Surrey Canada 100 each |
  Source of truth: Supabase `targets` (kind `monthly`, section 12.7); people without a row get the branch remainder rule above. Also pass `need` (target − MTD), `days_left` (working days after the report day this month) and `per_day` (ceil(need ÷ days_left)). The engine shows the **target card** with a progress bar and a **"✍️ Note from Mannveer"**: how many more are needed, the per-day pace, and three actions (call every new lead within 1 hour, follow up every payment-pending client today, ask each interested client for a decision date). In strict emails it adds "I will check your progress against this number every day."
- `note` (optional) = one extra line, e.g. "3 more retained puts you in the branch top 3."

### 11.6 Saturday "Your week" (`week`)
- On the **Saturday** 9:30 AM run (report day Friday), add `week = {label: "Mon 30 Nov – Fri 4 Dec", days:[{day, leads, calls, notes, retained}...], totals{...}, verdict}` covering Monday–Friday of that week (skip holidays and absent days, mark them "Absent" in `day`). `verdict` = 1–2 sentences on the week (mood rules apply). The daily sections, pending leads, overdue items and warnings still appear below it. Subject: `Your Week – <Full Name> – <range>` (warning prefix still applies).

### 11.7 Personal sign-off (`signoff`)
- One short line from Mannveer, written for that person, ending with "– Mannveer". Shown in italics above the signature.
- great/steady: appreciation ("Proud of the standard you are setting, Alisha. – Mannveer"). support: encouragement with a clear ask. strict: an instruction with a deadline ("I expect every one of these done by 3 PM today. – Mannveer").
- Never promise salary, bonus, leave or anything HR-related. Never mention other staff by name in a staff email.

### 11.8 Safety
- All numbers still come from this run's queries (rule 0.8). Personal fields never bypass warnings, grace, relief or exclusions (sections 2d, 4, 4a, 4b).
- Keep each email under ~45 KB after minifying (5.7).

## 12. Attendance, justification and the GitHub backup (added 5 Dec 2026 by Mannveer)

### 12.1 Attendance block in every staff email (`attendance`)
- From the 2a attendance call for the report day: `first_in` and `last_out` as local times ("9:52 AM"; empty if missing), `worked` (TotalHours), `status`, and when the shift start is known `shift_start`, `late_by` ("22 min") and `early_out`.
- **Canada office: Surrey (PT) time** (Mannveer, 24 Dec 2026). Zoho People returns every time in India time (`responseTimezone: Asia/Kolkata`), also for the Canada staff: "09:33 PM" is 9:03 AM in Surrey. Convert `FirstIn` / `LastOut` to `America/Vancouver` for Canada staff only (staff email + branch report); the day and the hours stay as Zoho gives them. India staff: no change.
- The engine shows three cards: CHECK-IN, CHECK-OUT, HOURS RECORDED.
- **Missing check-in or check-out** (one of the two times is empty) **and it was not an approved half day** (`half_day: true` when the status or leave says half day / 0.5 day): the email shows a red box asking the person to **reply to the email today with the reason and apply a regularization in Zoho People** ("If this was an approved half day, mention it."). This is an attendance issue, not a CRM strike.
- Record every missing check-in / check-out in the "Attendance" section of `claude/surrey-strike-log.md`.

### 12.2 No retainment → justification (`justify`)
- **Counselors** (Counselor, Manager Canada Team, Sales Canada Team, Sales and Filings Coordinator – **not OTC unless they have a personal target**) who were present and retained **0** clients on the report day (3b rule) get the red "💬 Retainment check – justification needed" box: *"Yesterday you had X leads assigned to you and Y leads you created. You made Z calls, but no client was retained."*, their month-to-date vs personal goal, and 3 questions to answer by reply (why, who they will retain this week, what is blocking). `justify = {leads_assigned, leads_created, calls, mtd, goal, closest[]}` – `closest` = up to 3 of their deals created this month with payment not yet confirmed (names only), or empty. `goal` = the personal target from 11.5. Anyone with a personal target (including Palak, OTC) is asked for justification.
- **Branch managers:** the branch report lists them in `zero_retained` = `[{name, leads_assigned, leads_created, calls, mtd}]` (a table) and asks the manager to reply with a branch justification and plan. Also `attendance_rows` = every present staff member with a missing check-in / check-out (Absent people shown as "Absent").

### 12.3 Charts (optional)
- `trend` = last 6 working days, oldest first, `{day: "Mon", date: "30 Nov", leads, calls, retained}`: `leads` = leads assigned to the person that day (Owner = user, Created_Time that day), `calls` = runbook 3 rule, `retained` = 3b rule (Counselor_Owner, Date_Confirmation that day). The engine draws **leads vs retained** bars per day plus a day-by-day table with the 6-day total and lead-to-retained %. `progress.my_goal` → goal card. **Always add both** – one Calls query per person for the 6 days + one Deals query for the office.
- The 7 AM preview uses `email_engine_extra.preview_email` (Surrey design).
- Sample of every template: repo `templates/previews/` and `templates/screenshots/`.

### 12.4 GitHub backup sender (repo `mannveersingh/surrey-email-assets`, public)
- When Claude usage runs out, the Claude.ai tasks fail and send nothing. A GitHub Actions workflow (`.github/workflows/backup-emails.yml`) runs after each Claude run, lists today's Zoho Mail **Sent** folder, and sends **only the emails that are missing**, built from live Zoho data with the same templates (`worker/src`).
- Backup times: India preview 7:45 AM IST; India staff + branch 10:30 and 11:30 AM IST; India 3 PM reminders 3:45 PM IST; Canada staff + branch 10:30 and 11:30 AM PT; Canada 3 PM reminders 4:00 PM PT; boss 7:30 and 8:30 PM PT.
- If Claude sent the same kind of email in the last 20 minutes, the backup waits 15 minutes first. If the Sent folder cannot be read, the backup sends nothing.
- `TEST_MODE` repo variable: `1` (default) = backup emails go only to mannveer@surreyic.com with "[TEST]". `0` = live.
- The backup uses fixed text (no AI), so its emails are less personal than Claude's but have the same numbers, warnings, CC rules and sections.
- **11 Dec 2026: Mannveer paused the Claude.ai scheduled tasks himself. GitHub Actions is now the MAIN sender** at the Claude times in section 1 (Supabase `supabase/claude_off_mode.sql` Part A, permanent; switch-back job `email-claude-back-on` inactive). The times above are now its own safety re-checks. If the Claude tasks are ever switched back on, run Part B of that file first.
- **Self-heal + watchdog (11 Dec 2026, Mannveer – no human work):** a failed GitHub email job is started again automatically (temporary problems) or fixed by Kiro (code errors) – the fix must pass strict safety rules and a live dry run before it is used; Mannveer gets a short report email each time. An hourly watchdog starts any send slot that has no successful run and keeps the workflows switched on. Details: AGENTS.md §3d.
- **Weekly look (11 Dec 2026, Mannveer):** every email changes its look every Monday by itself (`worker/src/themes.py`, 6 tested themes, all red gradients/blends (brand colour): header layout, banner icon, colours, a band with the weekday + work-habit chips, a daily colour strip and a weekly motto written by Kiro – checked, no digits/names/HR words). Red = problem, green = done, amber = waiting in every theme. The AI never changes HTML, numbers or warnings. Switch: `settings.yaml` → `email_theme`.
- **Never show that an email is automated (Mannveer, 11 Dec 2026):** no "automated", "generated", "system", "AI", "bot", "GitHub", "backup" or similar word in any email to staff, branch managers or bosses. Every email reads as a personal email from Mannveer.
- **On-time start (10 Dec 2026):** GitHub's own schedule starts runs hours late, so the backup is started by **Supabase pg_cron → GitHub API** at the times above (`supabase/email_triggers.sql` in the repo, token `github_dispatch_token` in `app_secrets`). GitHub's schedule stays as a fallback; a run that starts outside its local time window sends nothing and shows a yellow warning.
- The backup follows the same rules as this runbook: grace, relief, warning pause (settings `warning_pause`), exclusions 4a (retained clients, cancelled calls, Reema), 4b (3 PM items; if a person is not in the 3 PM log it is rebuilt), overdue = due before today.
- Warning level 3+: the backup never sends it to the employee; it sends the email ONLY to mannveer@surreyic.com with subject `[DRAFT – NOT SENT] …`.
- The backup changes a person's warning level **only when it sent that person's email itself**. If Claude sent it, Claude's level stands.

### 12.6 Deadline targets (dashboard Targets tab – first one: by 10 December 2026, set by Mannveer 7 Dec 2026, Ludhiana)
Deadline targets now come from Supabase `targets` (kind `deadline`, section 12.7): each row = person, `start_date`, `end_date` (the deadline), `target`. The rules below apply to every deadline, with its own dates. The first one, for reference:
| Person | Retained target by 10 Dec 2026 |
|---|---|
| Alisha Garg, Manisha Rajput, Gurbakshish Singh, Simranjeet Kaur Thandi, Shivani Battu | 17 each |
| Palak Rajput, Simranjeet Kaur Gill | 7 each |
| Indresh Kaur Gill, Payal Jain | 5 each |
- Counted with the 3b retained rule from the row's `start_date` up to the report day (Date_Confirmation, Counselor_Owner).
- **Every 9:30 AM email** to these staff, from the email sent on `start_date` while the report day is on or before the deadline (`end_date`), includes `deadline_target = {target, done, deadline_label: "10 December 2026", days_left, need, per_day, final}` → a block right under the intro: progress bar, "N DAYS LEFT", how many still needed and per day, and in red: **"If this target is not achieved by 10 December 2026, management will take action or issue a warning."** `days_left` = working days after the report day up to and including 10 Dec (Mon–Sat, minus holidays). `final` = true when the report day is 10 Dec (the 11 Dec email shows achieved / NOT achieved).
- The Ludhiana branch report includes `deadline_rows = [{name, target, done, per_day, days_left, deadline_label, final}]` → a "🎯 Retainment targets – by 10 December 2026" table, lowest progress first.
- In the boss run on the first working day after a deadline, list everyone who did not achieve it in the boss email Decisions. **Since 11 Dec 2026 a missed deadline target gives an automatic warning – see 12.8.**
- The monthly targets (11.5) still show in the target card further down.

### 12.8 Deadline RESULT day + new target launch (Mannveer, 11 Dec 2026 – used for every deadline, e.g. 10 Dec, 20 Dec)
Main goal of these emails: **reach the retainment targets** – motivate, show exactly where the person went wrong, show how to reach the next target easily.
**When:** the result is shown in the first 9:30 AM email after the deadline, i.e. when report day ≤ `end_date` < send date
(10 Dec deadline → 11 Dec email; a Sunday deadline such as 20 Dec → Monday 21 Dec email). Retained counted from `start_date` to `end_date` (3b rule).
**Payment requests:** Deals field `Initial_Payment_Request` (checkbox, label "Initial Payment Request"). A request "waits for confirmation" when it is
ticked and `Initial_Payment_Confirmation` ≠ 'Yes', on deals created from 30 days before `start_date`. Show the accounts status
(`Initial_Payment_Confirmation` No / Not Clear / empty, and `Reason_of_loss` e.g. "Payment Not Received").
**Three results per person:**
| Result | Rule | Staff email (block right under the intro) |
|---|---|---|
| 🏆 Achieved | retained ≥ target | Celebration graphic (trophy medal, "TARGET ACHIEVED", stars, full bar), congratulations, keep the habits. Subject starts "🏆 Target achieved – ". |
| ⏳ Payment confirmation pending | retained < target, but retained + waiting requests ≥ target | Hourglass graphic, "ALMOST THERE", a little congratulation; ask them to get the **accounts department and the branch manager** to confirm the payment today; list the deals with accounts status and CRM link. No warning. |
| ⚠️ Not achieved | retained + waiting requests < target | Strict tone. "TARGET NOT ACHIEVED", short by N, **warning issued**, "Why you did not reach it" (leads got, calls made, retained, days with 0 retained, calls per day and lead→retained % compared with the colleagues who achieved it, pending leads, unconfirmed requests), "What you must do today": reply with a written justification, meet the branch manager in person and explain everything, complete the target as soon as possible (+ ask accounts / branch manager to confirm any waiting payments). |
**Warning for "Not achieved":** +1 warning level on top of the current level (0 → WARNING 1, 1 → WARNING 2 …), **once per deadline**
(store the key `"<start>..<end>"` in `deadline_warned` of the person's `strike_log.json` entry so a second run never adds it again).
Level 3+ still follows 0.5 (draft only, never sent to the employee). No warning for grace staff or people with `warning_pause`.
**ONE WARNING PER DAY (Mannveer, 11 Dec 2026):** if the daily rules (4b) already raised the person's level in this run, the missed
target is recorded (`deadline_warned`) and named in the status text, but it does NOT add a second level that day.
Settings switch: `rules.deadline_miss_warning`. **Absent or on leave on the report day (Mannveer, 21 Dec 2026 – everybody gets their result on the result day):** the result is
sent in the SAME run as everybody else's, as a separate email "Retainment Target Result – <date> – <name>" (CC as the daily email), no check-in
needed. It applies the same rules: achieved = all warnings removed, missed = +1 warning (Warning 3+ draft unless approved, Warning 4 = termination
step). It goes out before the branch manager report, so the manager sees that person's result and warning too. If the send fails, the result is kept
(`deadline_carry` in strike_log) and sent by the next run.
**Branch manager – every day:** "💳 Initial Payment Request ticked – payment NOT confirmed" = all branch deals created in the last 60 days with
`Initial_Payment_Request` ticked and `Initial_Payment_Confirmation` ≠ 'Yes' (client, counselor, accounts status, CRM link), with the instruction to
check each deal today and send it to the accounts department so they set Initial Payment Confirmation to Yes.
**New target launch:** a deadline whose `start_date` is after the report day is announced in that email: "🚀 NEW RETAINMENT TARGET – N clients by <date>",
working days left, per day, a day-by-day track graphic (one tile per working day with the daily number, 🏁 at the end), 4 tips
("How to reach it easily"), and the red line "If this target is not achieved by <date>, management will take action or issue a warning."
**Branch manager email (same day):** "🏁 <date> retainment target – final result": 3 tiles (Achieved / Payment confirmation pending / Not achieved),
team bar, table (target, retained, waiting confirmation, result, warning); "Achieved – congratulate them in front of the team";
"Payment confirmation pending – confirm with accounts today" (deal list); "Not achieved – call each of them into your office today"
(their numbers + what to ask) with the meeting steps: call in one by one, ask why and listen, agree a solution for every problem, write a daily plan for
the new target, reply with each reason and plan by end of day; "🧭 how to reach the next target – where to focus" (team per-day number + morning huddle,
payments first, pair achievers with people who missed, no lead left behind, daily 5 PM check). Then the new target table ("🚀 New retainment target").
**Boss email:** on the first working day after a deadline, per branch the result scoreboard and names (achieved / payment pending / not achieved with
warning). Every day: **"Branch managers behind target – problem and solution"** for each branch behind its monthly pace or with people who missed a deadline:
problems (monthly X of Y and per-day need, who missed, people with 0 retained today, uncontacted leads) and solutions (morning huddle, one-to-ones
with those who missed and report back, accounts to confirm the waiting payments, leads called before 1 PM, evening check).
The GitHub backup does all of this in `worker/src/deadline.py` + `run.py`; templates: `deadline_result_block`, `deadline_block` (new target),
`deadline_final_section`, `boss_deadline_section`, `manager_review_section`. Samples: `templates/previews/*deadline_result*.html`, `staff_target_*.html`.

### 12.9 RESULT DAY at 12:00 PM (Mannveer, 21 Dec 2026)
Used on the dates in `settings.yaml` → `result_day` (first: Mon 21 Dec 2026, Ludhiana, for the 20 Dec target). Every other day is normal.
| Time (IST) | Who | What |
|---|---|---|
| 9:30 AM | Ludhiana staff | **nothing** |
| 9:30 AM | Ratika only (no CC) | "Result Day Notice" (professional): inform all staff that pending work (payments, confirmations, CRM) must be completed before **11:30 AM** (`payments_until`), result at **12:00 PM** (`send_at`); problems: "please email me"; who stands where; payments waiting for accounts |
| 12:00 PM | Ludhiana staff | the daily email with the target result (12.8) |
| 12:00 PM | Ratika (CC as always) | the full branch report, target result first |
- Karnal, Canada, filing, marketing and the 3 PM reminder are not changed.
- The 11:30 AM job does the 12:00 send: it waits, reads fresh data at 11:46 and sends at 12:00 (`worker/src/result_day.py`). The watchdog checks it at
  12:20 PM (job `india-result`). Payments confirmed on the result day itself, up to the moment the data is read, count for the old target.
- The announced result is saved once (`worker_state.deadline_results.json`) and used by the boss report, so it never changes later.
- **Staff email:** leads of the month *received = marked cold + became clients + still pending*. Not achieved: strict but never demotivating – the numbers, "Why is your
  target not complete? What is the problem?", reply to this email, +1 warning, meet the branch manager, "you can complete the next target". Achieved: big graphic, no month-leads box, and **all warnings are removed** (level 0, `deadline_cleared` in strike_log, once per deadline) – the email and the branch report say so.
- **Warning 4 because of a missed target = "Notice of Termination"** instead of the daily email: target, what was not completed, day-by-day work of the period, CRM / Forms
  activity next to the rest of the team (a comparison is only written as a mistake when the person was more than 15% below the team), meet the branch manager immediately.
  Written as an official letter (date, subject, Dear …, reasons, next steps, "Yours sincerely … on behalf of the Management"), the report is the Annexure.
  The branch report says clearly "<name> is terminated"; no email ever says "Mannveer's approval" – it says **management approval**.
  It is sent to the employee ONLY for the person Mannveer approved privately (GitHub secret `TERMINATION_APPROVED` = `<user id>:<deadline date>`). For anybody else it stays a
  draft to Mannveer (rule 0.4). After a sent notice the person gets no more daily emails or reminders (`terminated` in strike_log).
- Warning 3 stays a draft to Mannveer (rule 0.5) – EXCEPT a Warning 3 from a missed target whose end date is in `settings.yaml warning3_approved`
  (Mannveer approved the 20 Dec 2026 one): that result email is sent to the person with CC to the branch manager, and reports show "WARNING 3 issued".
- Test: Actions → Backup emails → Run workflow: mode `staff`, office `india`, dry `false`, **test `true`**, phase `morning` or `final`.
- Graphics: `graphics/*.png` (21 Dec: `result-day-v3`, `target-achieved-v3`, `target-missed-v3` (light, little text) – new names so mail apps do not show a cached old picture).

### 12.7 Targets from the dashboard (from 10 Dec 2026 – Mannveer sets them at s-dashboard-ecru.vercel.app/targets)
At the start of every 9:30 AM, 3 PM and boss run, read the targets with Supabase `execute_sql` (project surrey-dashboard):
```sql
select kind, staff_id, start_date, end_date, target from targets;          -- personal monthly + deadline targets
select code, monthly_target from branches;                                  -- ludhiana, karnal, surrey (= Surrey Canada)
```
- **Monthly** (`kind='monthly'`): for each person use the row with the newest `start_date` ≤ report day whose `end_date` is empty or ≥ report day → `my_goal` (11.5). No row → branch remainder rule (11.5). Branch target = `branches.monthly_target`.
- **Deadline** (`kind='deadline'`): show `deadline_target` (12.6) when `start_date − 1 day` ≤ report day ≤ `end_date`; several → the earliest `end_date`. `deadline_label` = "<day> <Month> <year>" of `end_date`.
- If Supabase cannot be read, use the values in 11.5 / 12.6 and tell Mannveer. Never invent a target. Never write to `targets` – only Mannveer changes it, in the dashboard.
The GitHub backup does exactly this in `worker/src/targets.py`.

### 12.5 Shared warning levels (Supabase, private)
- Supabase project `surrey-dashboard`, table `worker_state` (name → JSON): `strike_log.json` (`{user_id: {name, level, reminded, last_strike, clean_days}}`), `three_pm_log.json`, `sent_log.json`, `staff_dates.json`. Only the service-role key can read it; nothing private is stored in the public repo.
- After the 9:30 AM run updates `claude/surrey-strike-log.md`, also upsert the same levels into `worker_state.strike_log.json` (Supabase `execute_sql`, merge with `data || '<json>'::jsonb`). **For every person judged in the run, also write `"last_judged": "<report day>"`** (and `last_strike` = report day when there was a serious miss). The backup uses this to never raise a level twice for the same day. When a run starts, if `worker_state.updated_by` is `github` and newer than the project strike log, read the levels from Supabase first (the backup ran) and carry them into the project strike log.
