// Step 2 of sending: swap Zoho's one-time code for a short pass and send the report
// from the staff member's own Zoho Mail to Mannveer. Nothing is stored anywhere.
import { readFileSync } from "node:fs";

const TO = "mannveer@surreyic.com"; // fixed here on purpose: the page can never choose the receiver
const STAFF = /^[^@\s<>"]+@surreyic\.(com|ca)$/i;
const OFFICES = ["Ludhiana", "Karnal", "Surrey, Canada"];
const { questions } = JSON.parse(readFileSync(new URL("../questions.json", import.meta.url), "utf8"));

const esc = (s) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const clean = (v, max) => (typeof v === "string" ? v.trim().slice(0, max) : "");

export function buildEmail({ name, email, office, date, answers }) {
  const font = "font-family:Inter,'Segoe UI',Arial,sans-serif;";
  const flags = [];
  const rows = questions.map((q, i) => {
    const a = answers[q.id];
    const yes = q.choices && a.choice === q.choices[q.openOn];
    if (yes) flags.push(q.title);
    const text = [a.choice, a.text].filter(Boolean).join("\n") || "No answer";
    return `<tr><td style="padding:16px 28px;border-top:1px solid #ebd3d5;${yes ? "background:#fdf2f2;" : ""}${font}">
<div style="font-size:13px;color:#5f6670;">${i + 1}. ${esc(q.text)}</div>
<div style="font-size:15px;line-height:1.6;color:#2b2b2b;margin-top:6px;">${esc(text).replace(/\r?\n/g, "<br>")}</div></td></tr>`;
  });
  const day = new Date(`${date}T12:00:00Z`).toLocaleDateString("en-GB", {
    weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
  const subject = `${flags.length ? `[${flags.join(" + ")}] ` : ""}Daily Report – ${name} – ${office} – ${day}`;
  const content = `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#fbf6f6;"><tr><td align="center" style="padding:16px 8px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:640px;background:#ffffff;border:1px solid #ebd3d5;">
<tr><td style="background:#8a0f17;padding:22px 28px;color:#ffffff;${font}"><div style="font-size:22px;font-weight:700;">${esc(name)}</div>
<div style="font-size:14px;margin-top:4px;">Daily report · ${esc(office)} · ${esc(day)}</div></td></tr>
${rows.join("\n")}
<tr><td style="padding:14px 28px;border-top:1px solid #ebd3d5;font-size:13px;color:#5f6670;${font}">Sent by ${esc(email)} from the team questionnaire. Reply to this email to answer them.</td></tr>
</table></td></tr></table>`;
  return { subject, content };
}

// Returns the checked form, or null when something needed is missing.
export function readForm(b) {
  const form = { name: clean(b?.name, 80).replace(/\s+/g, " "), office: clean(b?.office, 40), date: clean(b?.date, 10), answers: {} };
  if (!form.name || !OFFICES.includes(form.office)) return null;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(form.date) || isNaN(Date.parse(form.date))) return null;
  for (const q of questions) {
    const raw = b.answers?.[q.id];
    const a = { choice: clean(raw?.choice, 60), text: clean(raw?.text, 4000) };
    if (q.choices) {
      if (!q.choices.includes(a.choice)) return null;
      if (a.choice !== q.choices[q.openOn]) a.text = "";
      else if (!a.text) return null;
    } else {
      a.choice = "";
      if (q.required && !a.text) return null;
    }
    form.answers[q.id] = a;
  }
  return form;
}

async function call(url, options) {
  const r = await fetch(url, { ...options, signal: AbortSignal.timeout(8000) });
  const j = await r.json().catch(() => ({}));
  return { ok: r.ok, status: r.status, j };
}

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  const fail = (status, error) => res.status(status).json({ error });
  if (req.method !== "POST") return fail(405, "failed");
  const { ZOHO_CLIENT_ID: id, ZOHO_CLIENT_SECRET: secret } = process.env;
  if (!id || !secret) return fail(503, "not_set_up");

  let form, code;
  try { form = readForm(req.body); code = clean(req.body?.code, 500); } catch { /* broken JSON */ }
  if (!form) return fail(400, "incomplete");
  if (!code) return fail(400, "expired");

  try {
    const token = await call("https://accounts.zoho.in/oauth/v2/token", {
      method: "POST",
      body: new URLSearchParams({ code, client_id: id, client_secret: secret, grant_type: "authorization_code",
        redirect_uri: `https://${req.headers.host}/` }),
    });
    if (!token.j.access_token) {
      console.error("token:", token.status, token.j.error); // error name only, never the code or answers
      return fail(401, "expired");
    }
    const headers = { Authorization: `Zoho-oauthtoken ${token.j.access_token}`, "Content-Type": "application/json", Accept: "application/json" };

    const acc = await call("https://mail.zoho.in/api/accounts", { headers });
    const box = (Array.isArray(acc.j.data) ? acc.j.data : []).find((a) => STAFF.test(a.primaryEmailAddress || ""));
    if (!box) {
      console.error("accounts:", acc.status);
      return fail(403, acc.ok ? "not_staff" : "failed");
    }
    const email = box.primaryEmailAddress;
    const { subject, content } = buildEmail({ ...form, email });
    const sent = await call(`https://mail.zoho.in/api/accounts/${encodeURIComponent(box.accountId)}/messages`, {
      method: "POST", headers,
      // plain ASCII JSON, so Hindi, Punjabi and “–” can never arrive broken
      body: JSON.stringify({ fromAddress: email, toAddress: TO, subject, content, mailFormat: "html" })
        .replace(/[^\x00-\x7f]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, "0")}`),
    });
    if (!sent.ok) {
      console.error("send:", sent.status);
      return fail(502, "failed");
    }
    return res.status(200).json({ ok: true, from: email });
  } catch (e) {
    console.error("send:", e?.name);
    // A timeout may happen after Zoho already accepted the mail, so the person is told to check Sent first.
    return fail(502, "unsure");
  }
}
