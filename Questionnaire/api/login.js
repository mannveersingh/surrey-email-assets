// Step 1 of sending: take the staff member to Zoho, so the report goes from THEIR OWN Zoho Mail.
// Vercel env vars: ZOHO_CLIENT_ID, ZOHO_CLIENT_SECRET (api-console.zoho.in → Server-based Application).
export default function handler(req, res) {
  const { ZOHO_CLIENT_ID: id, ZOHO_CLIENT_SECRET: secret } = process.env;
  const state = String(req.query.state || "");
  if (!id || !secret) return res.redirect(302, "/?error=not_set_up");
  if (!/^[\w-]{20,60}$/.test(state)) return res.redirect(302, "/?error=expired");
  const q = new URLSearchParams({
    client_id: id,
    response_type: "code",
    scope: "ZohoMail.accounts.READ,ZohoMail.messages.CREATE",
    access_type: "online", // no long-lived key is ever given to us
    redirect_uri: `https://${req.headers.host}/`,
    state,
  });
  res.redirect(302, `https://accounts.zoho.in/oauth/v2/auth?${q}`);
}
