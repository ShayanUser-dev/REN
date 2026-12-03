# Phase 3 — Technical architecture

## Existing stack audit

The checked-out repository contained one 1,105-line `main.py`: a FastAPI VLESS-over-WebSocket proxy with in-memory links, sessions, traffic counters, and an unrelated admin panel. It had no website, templates, database, listing model, or seller-upload storage. Reusing that application logic would have conflicted with the requested marketplace and left proxy endpoints exposed.

The deployment runtime is retained: **Python, uvicorn, and Render**. The unrelated proxy code is replaced. FastAPI/httpx/websockets/psutil are removed because the new application does not need them. A small project-owned ASGI layer keeps the production server modern while allowing the application to be imported and tested with only the Python standard library in offline environments.

```text
Browser
  ├─ server-rendered HTML / CSS / JS
  └─ validated multipart uploads
          │
      uvicorn (production ASGI server)
          │
      shiva.app:app  ────── shiva/http.py   request, response, routing
          │                 shiva/security.py  auth, CSRF, rate limits, signatures
          ├────────────── shiva/db.py        SQLite schema and query helpers
          ├────────────── shiva/forms.py     validation and normalization
          ├────────────── shiva/views.py     escaped, semantic HTML components
          └────────────── shiva/assets.py    upload validation/storage
          │
      data/shiva.sqlite3 + data/uploads/  (ignored, persistent disk required)
```

`main.py` prefers uvicorn when installed and falls back to a threaded standard-library development server. Render’s start command remains `python main.py`; a persistent disk should be mounted for `data/` in production. If the host has ephemeral storage, operators must configure external durable storage before accepting real listings.

## Data model

- `listings`: specifications, seller contact/consent, price, moderation status, review timestamps, independent-verification evidence, private management-token hash, publication date.
- `listing_photos`: seller-owned raster files, order, alt text, provenance note.
- `inquiries`: listing/contact/business inquiries, buyer reply consent, moderation state.
- `reports`: suspicious-listing reports and resolution state.
- `categories`: system and custom filter/category options by kind, sort order, active state.
- `settings`: configurable public contact details.
- `admin_sessions`: hashed session token, CSRF secret, expiry.

No demo rows are inserted at startup. Statistics are computed from actual rows.

## Request flow

1. ASGI scope/body is converted into a bounded `Request`; query, cookies, URL-encoded forms, and multipart forms are parsed with standard-library code.
2. Route matching uses an explicit table with whitelisted path parameters.
3. Public POSTs pass honeypot/timing/rate-limit checks, then field validation.
4. Database writes use parameterized SQL and short transactions.
5. Views escape all dynamic text; responses receive security headers and appropriate cache rules.
6. Static files are served only from an allowlisted directory after path normalization. Uploads are served from a separate directory with a strict filename regex and sniffing protection.

## Security decisions

- No default admin password. Set `ADMIN_PASSWORD_HASH` (preferred) or `ADMIN_PASSWORD`; with neither, `/admin/login` is disabled and explains the configuration requirement.
- Use `SECRET_KEY` in production for deterministic signatures and sessions across restarts. Set `SITE_URL` for canonical/OG URLs and secure cookies.
- Admin sessions store only a SHA-256 token hash and per-session CSRF secret. Every state-changing admin POST checks the CSRF token and auth cookie.
- Public forms include a honeypot field, HMAC-signed start time, a minimum completion time, and an IP-based sliding-window rate limit.
- Uploaded files must be JPEG, PNG, or WebP by byte signature; SVG/HTML/executables are rejected. Filenames are regenerated. Client-side canvas compression limits dimensions and payload before submission.
- Private seller contact fields are never placed in public HTML without the corresponding consent. Contact forms store inquiries rather than exposing private fields.
- SQL uses placeholders and enumerated sort/filter values. All user strings are HTML-escaped.
- `Content-Security-Policy` blocks third-party scripts and framing; `HSTS` is added on HTTPS origins.

## Image asset policy

Editorial artwork under `static/editorial/` is original SVG, documented in `assets/IMAGE_SOURCES.md`, and labelled as editorial—not stock photography and not SHIVA inventory. Real listing images are only those uploaded by the corresponding seller. A listing without images uses a distinct, explicitly labelled placeholder. External professional photography procurement remains an open legal/creative task because the sandbox cannot reach licensing sources; see `docs/05-image-sourcing.md`.

## Testability

`tests/asgi_client.py` calls the ASGI app directly, including multipart construction and cookie handling. `tests/test_app.py` exercises page routes, seller creation, moderation, search/filter/sort, contact and report flows, category/settings management, security headers/CSRF/XSS/path traversal, SEO files, and the empty-state guarantee. No browser or third-party package is required.
