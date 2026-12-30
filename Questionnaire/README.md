# Team questionnaire

One-page daily report. Staff listen to each question, type the answer and press **Send my report**.
Zoho asks them to sign in, and the report goes from **their own Zoho Mail** to mannveer@surreyic.com.

## Put it online (one time)

1. **Vercel** → sign in first, then open https://vercel.com/drop and drop this whole `Questionnaire` folder on the page.
   Choose the team, give the project a name (for example `surrey-questionnaire`) and press Deploy. GitHub is not needed.
   Done 30 Dec 2026: the live address is `https://bossreport-drab.vercel.app`.
2. **Zoho** → https://api-console.zoho.in → Add Client → **Server-based Applications**.
   - Homepage URL: `https://bossreport-drab.vercel.app`
   - Authorized Redirect URI: `https://bossreport-drab.vercel.app/` (with the `/` at the end)
3. **Vercel** → the project → Settings → Environment Variables → add both (type them only there, never in this public repo):
   - `ZOHO_CLIENT_ID`
   - `ZOHO_CLIENT_SECRET`
4. **Vercel** → Deployments → Redeploy. Open the website, fill it in and send one test report.

Give staff only that one address. Sending does not work from Vercel's other preview addresses, because Zoho accepts only the
address from step 2. If the address changes, change it in Zoho too.

## Upload a new version

Sign in to Vercel, open **this project's page** and drop the folder there. Do not use vercel.com/drop again: it always makes a new
project with a new address, and Zoho sending would stop working.

## Change the questions

Edit `questions.json`. The audio does not change by itself: replace the file with the same name in `audio/`
(for example `done.mp3` for the question with id `done`). You can record your own voice.
If an audio file is missing, the phone or computer reads the question aloud.

## Good to know

- Only `@surreyic.com` and `@surreyic.ca` Zoho accounts can send. The receiver is fixed in `api/send.js`.
- Answers are not stored on the website. They stay on the person's device until the report is sent.
- The page never opens another email app. If Zoho sending fails, it offers "Copy answers and open Zoho Mail".
- Zoho uses the account already signed in on that browser. If it is not a Surrey one, the page offers a sign-out button.
- Audio voice: Kokoro (open source, Apache 2.0).
