# Phase 1 — International competitor research

**Research status: constrained / honest.** This sandbox has no outbound DNS or HTTP access. Competitor websites and stock-photo sites could not be opened, so this report makes **no unverified claims about any competitor’s interface or features**. General product-strategy observations are labelled as assumptions. The implementation brief itself and the local DNS probe are the only verified inputs.

## 1. Access log (verified in this environment)

A `curl -L` probe was made to each URL from the build sandbox at implementation time. Every request returned `000`, zero bytes, and `curl: (6) Could not resolve host`. No HTML, screenshots, navigation, filters, listing pages, registration flows, mobile behaviour, or visual identities were observed.

| Research target | Attempted host | Verified result |
|---|---|---|
| BuyAndSellHair | `www.buyandsellhair.com` | DNS resolution failed; not inspected |
| Longhair Dreams | `www.longhairdreams.com` | DNS resolution failed; not inspected |
| IranianHair | `iranianhair.com` | DNS resolution failed; not inspected |
| Aurum Hair Dubai | `www.aurumhair.com` | DNS resolution failed; not inspected |
| AZ Hair Vietnam | `azhairvietnam.com` | DNS resolution failed; not inspected |
| APOHAIR | `apohair.com` | DNS resolution failed; not inspected |
| IndiaMART | `www.indiamart.com` | DNS resolution failed; not inspected |
| Alibaba | `www.alibaba.com` | DNS resolution failed; not inspected |
| Made-in-China | `www.made-in-china.com` | DNS resolution failed; not inspected |
| EchtHaar Direkt | `www.echthaar-direkt.de` | DNS resolution failed; not inspected |
| Hair Supplier | `hairsupplier.com` | DNS resolution failed; not inspected |
| Unsplash CDN | `images.unsplash.com` | DNS resolution failed; imagery not retrievable |
| Pexels CDN | `images.pexels.com` | DNS resolution failed; imagery not retrievable |
| Wikimedia uploads | `upload.wikimedia.org` | DNS resolution failed; imagery not retrievable |
| GitHub / raw GitHub / PyPI / npm registry | respective hosts | DNS resolution failed; no external source retrieval |

**Verified competitor findings:** none. In particular, no company statistics, certifications, partnerships, seller counts, traffic figures, prices, feature lists, or UI details are asserted here.

## 2. Research scope prepared for when web access is available

The brief names Iran, Turkey, the United Arab Emirates, Germany, the United Kingdom, the United States, India, Vietnam, China, Myanmar, Bangladesh, Australia, and European Union countries. The audit sheet below is a **research plan**, not a set of findings. Each target should be inspected on desktop and a narrow mobile viewport, with dated screenshots and source URLs.

| Dimension | Evidence to capture | Status |
|---|---|---|
| Website structure and sitemap | Public routes, footer links, language(s), page depth | Not inspected |
| Homepage layout | Above-the-fold proposition, visual hierarchy, CTA wording | Not inspected |
| Navigation | Labels, sticky behaviour, mobile menu, account entry points | Not inspected |
| Listing system | Card fields, photo treatment, pagination, empty state | Not inspected |
| Seller registration | Required fields, identity checks, moderation promise | Not inspected |
| Buyer experience | Discovery path, contact flow, saved searches/accounts | Not inspected |
| Search | Text search, typo handling, query persistence | Not inspected |
| Filtering | Available dimensions, counts, multi-select, reset | Not inspected |
| Listing information | Origin, length, weight, condition, processing, price, grades | Not inspected |
| Contact methods | On-site form, email, phone/WhatsApp, disclosure gating | Not inspected |
| Mobile experience | Tap targets, filter drawer, form length, image loading | Not inspected |
| Trust and verification | Evidence labels, badges, review process, report flow | Not inspected |
| Visual identity | Palette, typography, spacing, photography, logo | Not inspected |
| Strengths / weaknesses | Evidence-backed UX notes only | Not inspected |

Additional candidates for the same audit: regional B2B hair directories, wholesale extension suppliers, raw-hair collecting forums, professional salon-supply directories, and general cross-border B2B marketplaces in each named country. Domain names and company claims must be verified before inclusion; none are invented here.

## 3. Industry-context assumptions (explicitly unverified)

These are product hypotheses based on the brief and general marketplace-design practice. They are **not observations of the named competitors**:

1. Cross-border hair buyers may need to compare length, weight, origin, colour, condition, processing history, and quantity before initiating contact.
2. Marketing grades such as 10A, 12A, or 15A are not universally standardized certifications; a trustworthy interface should separate seller claims from platform review and independent verification.
3. Editorial photography can be mistaken for real inventory. A dedicated platform should visibly distinguish brand imagery from seller-submitted listing photographs.
4. Direct-trade models can create ambiguity around who handles payment, shipment, inspection, and disputes. The platform should state its non-involvement before contact.
5. A launch marketplace with no inventory should show a deliberate, useful empty state rather than fabricated listings.
6. Mobile users need filters that can be opened, changed, and reset without losing the search context.
7. Moderation before publication and a visible report flow are especially important when listings contain personal contact details and claims about natural hair.
8. International users benefit from plain English, descriptive URLs, structured metadata, and no dependence on a checkout metaphor.

## 4. Opportunities translated into SHIVA’s product direction

These decisions follow the brief and the assumptions above; they do not depend on unverified competitor claims.

- **Position the model in the first viewport:** a connection platform, not a shop or checkout.
- **Specification-first cards:** expose length, weight, origin, condition, price type, seller type, and date without forcing a click.
- **Three trust layers:** “Seller-declared”, “Platform-reviewed for publication” (completeness only), and “Independently verified” (never shown without recorded evidence).
- **Editorial / listing separation:** original editorial artwork is labelled; seller photos appear only on actual listings; photo-less listings use an explicit placeholder.
- **Honest launch state:** no demo inventory, no testimonials, no invented statistics, no fake verification.
- **Contact with consent:** private email/WhatsApp details are never rendered publicly without the seller’s channel-specific consent; a contact form creates a private seller-visible inquiry.
- **Filter parity on mobile:** compact filter drawer, clear-all, preserved query, and result count.
- **Moderation-first workflow:** submissions are pending; administrators approve, reject, edit, remove, review reports and inquiries, manage categories, and configure contact details.
- **Simple infrastructure:** SQLite, local protected uploads, server-rendered pages, and no payment/shipping modules.

## 5. Verification boundary

Before a public launch, a researcher with web access should revisit every target, record the date and URL, and replace the assumptions in section 3 with dated observations. This report deliberately does not claim that phase was completed under network isolation.
