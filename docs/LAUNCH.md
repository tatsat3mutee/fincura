# Launching Fincura

What is left before real people use it, in order. "You" means the owner: these need your accounts, money or legal name.

## Before launch (you)

1. **Turn hosting back on.** On 26 December 2026 both Render sites answered "Service Suspended", by the owner.
2. **Put the app and the API on one address.** They are on two `onrender.com` hosts, which browsers treat as different sites. Safari and iPhones will probably sign people out on every reload. Either:
   - give them `app.yourdomain` and `api.yourdomain`, then set `VITE_API_URL`, `FRONTEND_URL`, `ALLOWED_ORIGINS` and `GOOGLE_REDIRECT_URI` to match; or
   - add a rewrite from `/api/*` on the static site to the API, leave `VITE_API_URL` empty, and point `GOOGLE_REDIRECT_URI` at the app's own address.

   Update the redirect address in Google Cloud too. Then test sign-in and reload on a real iPhone.
3. **Set your name and a contact address**: `VITE_OPERATOR_NAME` and `VITE_CONTACT_EMAIL` on the frontend. Until then the privacy page says the address is still to come.
4. **Verify the email domain in Resend** and set `RESEND_API_KEY` and `FROM_EMAIL`. Without it, password resets and verification do not arrive.
5. **Have a lawyer read** `/privacy` and `/terms`. They describe what the code does; they are not legal advice.
6. **Pay with a real UPI app.** Make a split, then scan the QR and press "Open a UPI app" on Android and iPhone. The code's contents are tested, but some UPI apps may refuse links to personal IDs.
7. **Import one real statement from each bank your first users have.** The reader is tested on made-up files only.
8. **Turn on Neon backups** and restore one once.
9. **Check rate limits behind Render.** Limits use the caller's address, which may be Render's proxy. If so, everyone shares one limit and gunicorn needs `--forwarded-allow-ips`.

## Known and accepted

`npm audit` still lists React Router 6 (one high, one moderate). The warnings are about sending people to addresses taken from user input and about server rendering; Fincura does neither. The fix is version 7, a separate upgrade.

## Integrations

| What | Now | How to add it |
|---|---|---|
| UPI QR and pay link | Built. Money goes straight to the person; Fincura never touches it | Nothing |
| Statement import (PDF, Excel, CSV) | Built, including locked PDFs | Add a test for each bank format that fails |
| Email (Resend) | Built | Step 4 |
| Google sign-in | Built | Set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. To hide the button, set `VITE_GOOGLE_SIGN_IN=off` |
| Error reports (Sentry) | Built, off | Set `SENTRY_DSN` and `VITE_SENTRY_DSN` |
| Payments (Razorpay UPI AutoPay) | Not built | Only once people want to pay. Needs business KYC, a plan, a webhook and a `subscriptions` table. About 2% plus 0.9–0.99% plus GST; confirm on their pricing page |
| Automatic bank feeds (Account Aggregator) | Not built | Only firms regulated by RBI, SEBI, IRDAI or PFRDA can receive the data, so it needs a regulated partner |
| Reading bank SMS | Not possible in a web app | Needs an Android app and Google Play's SMS permission review. Whether expense trackers qualify is not confirmed |
| Adding entries offline | Not built | The app opens offline but cannot save |

## India's data protection law (DPDP)

The main duties are expected to apply from about 13 May 2027 (sources differ by a day or so). No exemption for start-ups was found.

| Duty | Where it stands |
|---|---|
| Clear notice and consent | Built. Asked at sign-up, and once of existing and Google accounts; the date is stored |
| See, correct and export data | Built: Settings, "Your data" |
| Withdraw and erase | Built: Settings, "Delete account" |
| Adults only | People confirm they are 18; age is not checked |
| Contact for complaints | You: step 3 |
| Tell people and the Board of a breach, with a full report in 72 hours | You: write down who does what |
| Contracts with Render, Neon, Resend, Google, Sentry | You |

## What people say they want

**Reddit could not be read**: it blocks automated access. These come from blogs, several of them written by competing apps, so treat them as leads and not proof.

| Complaint | What Fincura does |
|---|---|
| Free trackers turn into loan apps | No loans, no ads, and it says so |
| Unease about SMS and bank passwords | Asks for neither |
| Too many small UPI payments to type | One-line adding ("auto 120") and statement import |
| Forms are slow | Amount, day and category are read from the line |
| Apps break when a bank changes its format | Columns are found by their headings, not by bank |
| Free apps put basics behind a paywall | Nothing is locked |

To hear it first-hand, paste threads from r/IndiaInvestments, r/personalfinanceindia or r/IndianStreetBets into a session, or ask 20 couples to use it for one full salary month.
