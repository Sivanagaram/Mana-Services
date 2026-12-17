# Mana Services — Cost Rules (must always be followed)

The owner's rule: **this app must never cost money and must never create a bill — now or in the future.**
Anyone working on this project (people or AI assistants) must follow every rule below.

## Rules

1. **Free plans only.** Use only Vercel **Hobby** and Neon **Free** (and GitHub Free). Never choose a paid plan.
2. **Never add a credit/debit card** or any payment method to Vercel, Neon, GitHub or any other service.
   Without a card on file, no bill is possible.
3. **Never click "Upgrade"**, start a trial, or enable any paid add-on, usage-based feature or "pay as you go".
4. **No paid APIs or services**: no SMS/OTP, no AI models, no paid maps, no paid email, no paid storage.
5. **Only free, non-expiring open-source licenses** (MIT, BSD, Apache-2.0, PostgreSQL License, LGPL, PSF).
6. **If a free limit is reached, stop. Do not pay.** No permission from the owner is needed to stop.
   - The app stops itself: when the database reaches **400 MB** (`MANA_MAX_DB_MB`, below Neon's 0.5 GB),
     new registrations, photos and reviews are refused with a friendly message (HTTP 507).
     Viewing workers, calling, and admin clean-up keep working.
   - Neon Free stops accepting data / pauses compute at its own limit — it does not charge.
   - Vercel Hobby pauses the site at its monthly limit until the next month — it does not charge.
7. **If any provider ever asks for a card, or announces that the free plan ends:** do not add a card.
   Export the data (free `pg_dump`) and move to another free option, or let the site pause.
8. **To free space:** an admin can delete old/rejected workers and bad reviews in the Admin page.

## Conditions (how the free limits behave)

| Service | Free limit (Dec 2026) | What happens at the limit | Can it bill? |
|---|---|---|---|
| Vercel Hobby (frontend + API) | Monthly free usage (requests, bandwidth, function time) | Site pauses until next month | No — no card, Hobby can't be charged |
| Neon Free (database + photos) | 0.5 GB storage, monthly compute hours | Stops new writes / compute pauses | No — free plan, no card |
| App's own guard | 400 MB database | Refuses new data (507), keeps working read-only | — |
| GitHub Free (code) | Public repos are free | — | No |

Providers can change their plans in the future. Even then they cannot take money without a card
and an accepted paid plan — so rules 2 and 3 are the final protection.
