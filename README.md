# SHIVA HAIR COMPANY

A premium, English-only international marketplace for connecting sellers and buyers of natural Iranian human hair. SHIVA is a **connection platform**, not a retail store: it does not process payments, hold funds, manage shipments, guarantee transactions, or present seller inventory as its own.

## Run locally

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY="replace-with-a-long-random-value"
export ADMIN_PASSWORD_HASH="$(python scripts/hash_password.py)"
export SITE_URL="http://localhost:8000"
export SHIVA_DATA_DIR="$(pwd)/data"
python main.py
```

If `uvicorn` is unavailable, `python main.py` automatically uses the included threaded standard-library development server. Production uses uvicorn.

Run the complete end-to-end suite:

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

## Required configuration

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs form-timing tokens and hashes rate-limit/session data. Required in production. |
| `ADMIN_PASSWORD_HASH` | Preferred admin credential. Generate with `python scripts/hash_password.py`. |
| `ADMIN_PASSWORD` | Development alternative to the hash. Never commit either value. |
| `SITE_URL` | Canonical absolute origin, for example `https://shiva.example`. Enables secure cookies/HSTS. |
| `SHIVA_DATA_DIR` | Durable directory containing `shiva.sqlite3` and `uploads/`. **Must be on a persistent disk.** |
| `TRUST_PROXY_HEADERS` | Set `1` only behind a trusted proxy; `0` when exposed directly. |
| `SHIVA_CONTACT_EMAIL`, `SHIVA_CONTACT_WHATSAPP`, `SHIVA_BUSINESS_EMAIL` | Optional initial public contact values. Admin settings override them. |
| `SHIVA_SMTP_*` | Optional notification email for seller introductions; inquiries are always stored even if mail is not configured. |

No admin password, company address, phone number, email, certification, partnership, statistic, listing, or testimonial is included by default.

## Operating the admin dashboard

1. Visit `/admin/login` and sign in with the configured credential. With no credential configured, login is disabled by design.
2. Use **Listings** to approve, reject, return to pending, or remove submissions. Approval is a completeness/policy review, not authentication.
3. Open a listing to edit specifications, remove photographs, record a moderation note, or set independent verification. An “Independently verified” public label requires an evidence summary and must never be applied automatically.
4. Use **Inquiries** and **Reports** to review direct-introduction records and suspicious-listing reports.
5. Use **Categories** to add, rename, sort, activate, or delete custom options. Required system options cannot be deleted. New origins appear in public filters only when an approved listing uses them.
6. Use **Contact Settings** to enter the company’s real public email, WhatsApp, and business enquiry email. Blank values display “Not configured”.

Sellers receive a one-time private management URL after submission. It allows edits, photo removal, inquiry review, and withdrawal. Editing an approved listing returns it to moderation. The URL is a capability link and cannot be recovered if lost.

## Storage and deployment

The application stores records in SQLite and seller-uploaded JPEG/PNG/WebP files under `SHIVA_DATA_DIR`. `render.yaml` provisions a 1 GB persistent disk at `/var/data`; free/ephemeral hosting is not suitable for real listings. Back up the database and uploads together. All uploads are signature-validated, renamed, served with `nosniff`, and never interpreted as active content.

## Image and research status

External competitor websites and stock-photo providers were unreachable from the build sandbox. No competitor UI feature claims or third-party photo licenses were invented. The site uses uniquely generated, first-party SVG editorial artwork, explicitly labelled as artwork and never used as real inventory imagery. See:

- `docs/01-competitor-research.md`
- `docs/02-design-and-specification.md`
- `docs/03-architecture.md`
- `docs/05-image-sourcing.md`
- `assets/IMAGE_SOURCES.md`
- `docs/FINAL_REPORT.md`

Professional licensed photography remains a pre-launch creative and legal task.

## Architecture

- Python ASGI application served by uvicorn
- Server-rendered, accessible HTML; custom CSS/JS with no third-party runtime dependencies
- SQLite database with parameterized queries
- Persistent local seller-photo storage
- CSRF-protected, hashed-session admin area
- Public-form honeypots, signed timing tokens, and rate limits
- SEO metadata, sitemap, robots.txt, microdata, and clean URLs
