# Phase 2 — Design direction, sitemap, feature specification

## 1. Brand direction

**SHIVA HAIR COMPANY** is an international connection platform for natural Iranian human hair. The identity is corporate, editorial, quiet, and assured. The wordmark is typography only: no crowns, scissors, hair icons, or decorative emblems. “EST. 2014” is used sparingly as a supporting detail.

- Primary black `#111111`; ivory `#F5F1E9`; champagne `#C6AE83`; warm gray `#77736D`; white `#FFFFFF`.
- Editorial serif for selected headlines (`Iowan Old Style`, `Baskerville`, `Georgia` stack); modern sans for interfaces (`Inter`, `Helvetica Neue`, `Arial` stack). No network-hosted fonts.
- Generous whitespace, fine rules, small-caps labels, restrained motion, and asymmetrical editorial compositions.
- No pink beauty-salon styling, dense marketplace cards, checkout language, fake badges, or decorative iconography.

## 2. Sitemap

| Route | Purpose | Public |
|---|---|---|
| `/` | Positioning, featured real listings, categories, model, audiences, company, final CTA | Yes |
| `/marketplace` | Approved listings, search, filters, sorting, empty state | Yes |
| `/sell-hair` | Seller submission with photographs and declarations | Yes |
| `/listing/{id}` | Specification, gallery, trust layers, consent-gated contact, report | Yes |
| `/buyers` | International buyer guidance | Yes |
| `/about` | Corporate introduction, no invented history/details | Yes |
| `/contact` | Contact/business inquiry forms and configurable contact placeholders | Yes |
| `/manage/{token}` | Private, unguessable seller management link shown once | Capability URL |
| `/report/{id}` | Suspicious-listing report | Yes |
| `/admin/login` | Administrator sign-in | Auth page |
| `/admin` | Marketplace statistics | Auth required |
| `/admin/listings` | Moderation queue and listing management | Auth required |
| `/admin/listings/{id}` | Edit listing and verification evidence | Auth required |
| `/admin/inquiries` | Seller/contact/business inquiries | Auth required |
| `/admin/reports` | Suspicious-listing reports | Auth required |
| `/admin/categories` | Add, rename, sort, activate, and remove categories | Auth required |
| `/admin/settings` | Configure public contact details | Auth required |
| `/robots.txt`, `/sitemap.xml`, `/health` | Crawler and operational endpoints | Yes |
| `/media/{filename}` | Validated seller-uploaded raster images only | Yes, sanitized |

## 3. Page specification

### Homepage
Exact hero proposition: **“Where Natural Iranian Hair Meets the World.”** Supporting line and CTAs follow the brief. Featured listings are sourced only from approved database records; with an empty database, an explicit invitation to list appears. Sections A–G are implemented in the requested order. Editorial visuals are labelled as original artwork, not inventory photographs.

### Marketplace
Server-rendered result grid with text search, hair type, origin, length bucket, colour, weight bucket, price type, and five sort modes. Query-string state is preserved. Origin options show “Iranian” plus only origins present in approved listings. No seeded or fictional listings. Each card contains the full requested specification set and listing date. Mobile filters use a drawer.

### Seller submission and management
All requested fields plus currency, privacy/contact consent, accuracy declaration, and review acknowledgement. Client-side canvas optimization resizes/compresses photographs before upload; the server validates signatures, extension, count, and size. A listing is `pending` until an administrator approves it. A one-time private management URL allows the seller to edit specifications, add/remove photographs, withdraw the listing, and see buyer inquiries. Editing an approved listing returns it to review.

### Listing details and contact
Seller photographs are shown in a gallery; no photograph means a clearly labelled placeholder. All characteristics are identified as seller-declared; approved listings are marked “reviewed for publication” only. Independent verification appears only when an administrator records evidence. WhatsApp and email links are rendered only with channel-specific consent. The contact form stores a private introduction accessible from the seller’s management page; buyers consent to share their reply address. The page states that negotiation, payment, shipping, inspection, and dispute handling are outside SHIVA’s role.

### Buyers, About, Contact
Buyers page explains individual, wholesale, bulk, and professional sourcing without claiming inventory or guarantees. About contains only the company name, 2014 establishment, Iranian natural-human-hair focus, and platform role. Contact stores inquiries and shows “Not configured” until an administrator or environment variable supplies an email/WhatsApp value.

### Administration
Password-derived PBKDF2 authentication, persistent hashed sessions, per-session CSRF tokens, and no default password. Admin tools cover moderation, editing, removal, reports, inquiries, statistics, categories, and public contact details. Approving a listing records a platform publication review—not an authenticity certification.

## 4. Trust model

| Layer | Meaning | Display rule |
|---|---|---|
| Seller-declared | Information supplied by the seller | Always shown with listing specifications |
| Platform-reviewed | Listing completeness and policy review by an administrator | Shown only after approval; explicitly not authentication |
| Independently verified | Third-party evidence recorded by an administrator | Never automatic; requires status and evidence text |

Marketing grade labels are not presented as standardized quality certifications. Processing history and condition are free of grade assumptions. Every public listing has a report link. Administrators can remove suspicious records and resolve reports.

## 5. Non-functional specification

- English-only copy; clean URLs; canonical, title, description, Open Graph, Twitter, JSON-LD, sitemap, and robots metadata.
- Semantic landmarks, skip link, labelled controls, visible focus, reduced-motion support, and contrast-aware palette.
- No external scripts, fonts, trackers, or runtime CDN dependencies. Original optimized SVG artwork and compressed seller uploads.
- CSP, `nosniff`, frame denial, referrer policy, HSTS over HTTPS, secure/HttpOnly admin cookies, CSRF tokens, honeypots, signed timing tokens, per-IP POST rate limits, parameterized SQL, output escaping, and strict upload signatures.
- SQLite database and local `data/uploads/` storage; no separate database service, object store, payment provider, or shipping service.

## 6. Explicitly out of scope

Checkout, payment escrow, shipment management, transaction guarantees, inventory ownership, authentication of hair origin, fake testimonials, fabricated supplier profiles, and default contact information.
