"""End-to-end ASGI tests for the SHIVA marketplace."""
from __future__ import annotations

import base64
import html
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

TEMP = tempfile.mkdtemp(prefix="shiva-tests-")
os.environ["SHIVA_DATA_DIR"] = str(Path(TEMP) / "data")
os.environ["SHIVA_DB_PATH"] = str(Path(TEMP) / "shiva.sqlite3")
os.environ["SECRET_KEY"] = "integration-test-secret-key"
os.environ["ADMIN_PASSWORD"] = "unit-test-admin-password"
os.environ["SITE_URL"] = "https://shiva.test"
os.environ["TRUST_PROXY_HEADERS"] = "0"
os.environ["SHIVA_TEST_MODE"] = "1"

from asgi_client import Client  # noqa: E402
from shiva import config, db, security  # noqa: E402
from shiva.app import app  # noqa: E402

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l7cAAAAASUVORK5CYII="
)


def token() -> str:
    return security.make_form_token(age_seconds=10)


def base_listing(**overrides):
    data = {
        "form_token": token(),
        "title": "Natural black raw hair 55 cm",
        "full_name": "Seller Example",
        "email": "seller@example.test",
        "whatsapp": "+441234567890",
        "country": "Iran",
        "seller_type": "individual",
        "hair_origin": "iranian",
        "hair_type": "raw",
        "length_cm": "55",
        "color": "natural-black",
        "weight_grams": "750",
        "condition": "untreated",
        "processing_history": "Washed only, no chemical treatment reported.",
        "price_type": "fixed",
        "price": "250.00",
        "currency": "USD",
        "description": "A factual seller-declared description of a single natural hair lot.",
        "show_email": "1",
        "show_whatsapp": "1",
        "inquiry_consent": "1",
        "accuracy_consent": "1",
        "client_optimized": "1",
    }
    data.update(overrides)
    return data


def extract(pattern: str, text: str, group: int = 1) -> str:
    match = re.search(pattern, text, re.S)
    if not match:
        raise AssertionError(f"Could not find {pattern!r} in response")
    return html.unescape(match.group(group))


def fresh_client() -> Client:
    return Client(app, client_ip="203.0.113.77")


def login(client: Client) -> str:
    response = client.post(
        "/admin/login",
        form={"form_token": token(), "password": "unit-test-admin-password"},
    )
    assert response.status == 303, response.text[:500]
    page = client.get("/admin")
    return extract(r'name="csrf_token" value="([^"]+)"', page.text)


def create_listing(client: Client, *, photo: bool = True, **overrides):
    data = base_listing(**overrides)
    files = [("photos", "seller-hair.png", PNG, "image/png")] if photo else []
    response = client.post("/sell-hair", form=data, files=files)
    assert response.status == 200, response.text[:1000]
    assert "Submission received" in response.text
    manage_url = extract(r'id="manage-url" type="text" value="([^"]+)"', response.text)
    with db.get_db() as conn:
        row = conn.execute("SELECT id FROM listings WHERE title = ?", (data["title"],)).fetchone()
    assert row is not None
    return row["id"], manage_url, data


def approve(client: Client, listing_id: str, csrf: str) -> None:
    response = client.post(
        f"/admin/listings/{listing_id}/status",
        form={"csrf_token": csrf, "status": "approved", "review_note": "Complete for publication."},
    )
    assert response.status == 303, response.text[:500]


class MarketplaceTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP, ignore_errors=True)

    def setUp(self):
        security.clear_rate_limits()
        with db.get_db() as conn:
            for table in ("inquiries", "reports", "listing_photos", "listings", "categories", "settings", "admin_sessions"):
                conn.execute(f"DELETE FROM {table}")
        db.init_db()
        shutil.rmtree(config.uploads_dir(), ignore_errors=True)
        config.uploads_dir().mkdir(parents=True, exist_ok=True)

    def test_navigation_empty_state_and_no_fake_business_information(self):
        client = fresh_client()
        paths = ["/", "/marketplace", "/sell-hair", "/buyers", "/about", "/contact", "/admin/login"]
        for path in paths:
            response = client.get(path)
            self.assertEqual(response.status, 200, f"{path}: {response.text[:300]}")
            self.assertIn('<html lang="en">', response.text)
            self.assertIn("SHIVA HAIR COMPANY", response.text)
            self.assertIn("Skip to main content", response.text)
        home = client.get("/")
        self.assertIn("Where Natural Iranian Hair Meets the World.", home.text)
        self.assertIn("Connecting hair sellers, professional suppliers, and international buyers", home.text)
        self.assertIn("No published listings yet", home.text)
        self.assertIn("No sample listings, photographs, sellers, or testimonials", home.text)
        marketplace = client.get("/marketplace")
        self.assertIn("No listings match this view", marketplace.text)
        contact = client.get("/contact")
        self.assertIn("Not configured", contact.text)
        self.assertNotIn("Customer testimonials", home.text)
        self.assertNotIn("★★★★★", home.text)
        self.assertNotIn("certified partner", home.text.lower())
        # Every internal navigation and CTA link from the homepage resolves.
        links = set(re.findall(r'href="(/[^"#?]*)"', home.text))
        self.assertGreaterEqual(len(links), 6)
        for link in links:
            if link.startswith("/media/"):
                continue
            linked = client.get(link)
            self.assertIn(linked.status, (200, 302), f"Broken link {link}: {linked.status}")

    def test_seo_security_headers_static_assets_and_traversal(self):
        client = fresh_client()
        page = client.get("/marketplace")
        for expected in (
            '<link rel="canonical" href="https://shiva.test/marketplace">',
            'property="og:title"',
            'name="twitter:card"',
            'itemtype="https://schema.org/Organization"',
            'name="keywords" content="Iranian Human Hair',
        ):
            self.assertIn(expected, page.text)
        self.assertEqual(page.header("X-Frame-Options"), "DENY")
        self.assertEqual(page.header("X-Content-Type-Options"), "nosniff")
        self.assertIn("default-src 'self'", page.header("Content-Security-Policy"))
        self.assertNotIn("unsafe-inline", page.header("Content-Security-Policy"))
        robots = client.get("/robots.txt")
        self.assertEqual(robots.status, 200)
        self.assertIn("Disallow: /admin/", robots.text)
        self.assertIn("Sitemap: https://shiva.test/sitemap.xml", robots.text)
        sitemap = client.get("/sitemap.xml")
        self.assertEqual(sitemap.status, 200)
        self.assertIn("https://shiva.test/marketplace", sitemap.text)
        css = client.get("/static/css/site.css")
        js = client.get("/static/js/site.js")
        hero = client.get("/static/editorial/hero-editorial.svg")
        self.assertEqual((css.status, js.status, hero.status), (200, 200, 200))
        self.assertEqual(client.get("/static/../requirements.txt").status, 404)
        self.assertEqual(client.get("/media/not-a-file.jpg").status, 404)
        self.assertEqual(client.get("/missing-page").status, 404)
        self.assertEqual(client.get("/health").json()["status"], "ok")

    def test_seller_validation_submission_moderation_and_listing_details(self):
        client = fresh_client()
        invalid = client.post("/sell-hair", form={"form_token": token(), "title": "x"})
        self.assertEqual(invalid.status, 400)
        self.assertIn("Enter your full name", invalid.text)
        bad_file = client.post(
            "/sell-hair",
            form=base_listing(),
            files=[("photos", "not-an-image.svg", b"<svg onload='alert(1)'></svg>", "image/svg+xml")],
        )
        self.assertEqual(bad_file.status, 400)
        self.assertIn("Photographs must be JPEG", bad_file.text)
        listing_id, manage_url, data = create_listing(client)
        self.assertEqual(client.get(f"/listing/{listing_id}").status, 404)
        self.assertIn("No listings match this view", client.get("/marketplace").text)
        csrf = login(client)
        approve(client, listing_id, csrf)
        marketplace = client.get("/marketplace")
        detail = client.get(f"/listing/{listing_id}")
        self.assertEqual(marketplace.status, 200)
        self.assertEqual(detail.status, 200)
        for value in (data["title"], "Iranian", "Raw Hair", "55 cm", "750 g", "Natural Black", "Fixed Price", "USD 250.00", "Individual Seller"):
            self.assertIn(value, marketplace.text)
        for value in ("Processing history", "Seller-declared", "Platform-reviewed", "No independent verification evidence is on file", "Contact Seller", "WhatsApp", "Email"):
            self.assertIn(value, detail.text)
        self.assertNotIn(data["email"], detail.text)
        self.assertNotIn(data["whatsapp"], detail.text)
        self.assertIn("Seller-submitted listing photograph", detail.text)
        self.assertEqual(client.get(manage_url.replace("https://shiva.test", "")).status, 200)
        self.assertIn("Private seller management", client.get(manage_url.replace("https://shiva.test", "")).text)

    def test_approval_filters_sorting_and_search(self):
        client = fresh_client()
        first_id, _, _ = create_listing(client)
        second_id, _, _ = create_listing(client, title="Second long virgin hair lot", hair_type="virgin", length_cm="75", weight_grams="2500", color="dark-brown", price="700.00")
        csrf = login(client)
        approve(client, first_id, csrf)
        approve(client, second_id, csrf)
        self.assertIn("Second long virgin hair lot", client.get("/marketplace?hair_type=virgin").text)
        self.assertNotIn("Natural black raw hair 55 cm", client.get("/marketplace?hair_type=virgin").text)
        self.assertIn("Natural black raw hair 55 cm", client.get("/marketplace?length=50-60").text)
        self.assertNotIn("Second long virgin hair lot", client.get("/marketplace?length=50-60").text)
        self.assertIn("Second long virgin hair lot", client.get("/marketplace?weight=1-5kg").text)
        self.assertIn("Second long virgin hair lot", client.get("/marketplace?color=dark-brown").text)
        self.assertIn("Second long virgin hair lot", client.get("/marketplace?q=Second").text)
        high = client.get("/marketplace?sort=price-high").text
        self.assertLess(high.index("Second long virgin hair lot"), high.index("Natural black raw hair 55 cm"))
        long = client.get("/marketplace?sort=length").text
        self.assertLess(long.index("Second long virgin hair lot"), long.index("Natural black raw hair 55 cm"))
        self.assertIn("Iranian", client.get("/marketplace").text)
        self.assertNotIn('value="turkish"', client.get("/marketplace").text)

    def test_direct_contact_inquiries_reports_and_verification_evidence(self):
        client = fresh_client()
        listing_id, manage_url, data = create_listing(client)
        csrf = login(client)
        approve(client, listing_id, csrf)
        whatsapp = client.get(f"/listing/{listing_id}/contact/whatsapp")
        email = client.get(f"/listing/{listing_id}/contact/email")
        self.assertEqual((whatsapp.status, email.status), (302, 302))
        self.assertIn("https://wa.me/", whatsapp.location)
        self.assertIn("mailto:", email.location)
        inquiry = client.post(
            f"/listing/{listing_id}/inquiry",
            form={"form_token": token(), "name": "Buyer Example", "email": "buyer@example.test", "message": "Please tell me more about the declared specifications and terms.", "reply_consent": "1"},
        )
        self.assertEqual(inquiry.status, 303)
        self.assertIn("notice=inquiry-sent", inquiry.location)
        admin_inquiries = client.get("/admin/inquiries")
        self.assertIn("buyer@example.test", admin_inquiries.text)
        manage_path = manage_url.replace("https://shiva.test", "")
        manage = client.get(manage_path)
        self.assertIn("Please tell me more about the declared specifications", manage.text)
        self.assertIn("mailto:buyer@example.test", manage.text)
        report = client.post(
            f"/report/{listing_id}",
            form={"form_token": token(), "reason": "misleading", "details": "The seller description appears inconsistent with the photographs.", "reporter_email": ""},
        )
        self.assertEqual(report.status, 303)
        self.assertIn("Misleading information", client.get("/admin/reports").text)
        edit = base_listing(csrf_token=csrf, status="approved", verification_status="verified", verification_evidence="Independent laboratory sample record checked by administrator on file.", review_note="Evidence checked.")
        edit.pop("form_token", None)
        saved = client.post(f"/admin/listings/{listing_id}", form=edit)
        self.assertEqual(saved.status, 303, saved.text[:1000])
        detail = client.get(f"/listing/{listing_id}")
        self.assertIn("Independently verified", detail.text)
        self.assertIn("Independent laboratory sample record", detail.text)
        self.assertIn("Independent evidence on file", client.get("/marketplace").text)

    def test_admin_categories_settings_csrf_and_logout(self):
        client = fresh_client()
        self.assertEqual(client.get("/admin").status, 303)
        csrf = login(client)
        invalid = client.post("/admin/listings/missing/status", form={"csrf_token": "wrong", "status": "approved"})
        self.assertIn("error=csrf", invalid.location)
        added = client.post(
            "/admin/categories/add",
            form={"csrf_token": csrf, "kind": "origin", "label": "Test Origin", "slug": "test-origin", "sort_order": "120"},
        )
        self.assertEqual(added.status, 303)
        self.assertIn("Test Origin", client.get("/admin/categories").text)
        self.assertNotIn("Test Origin", client.get("/marketplace").text)  # no approved listing supports it
        category_id = extract(r'action="/admin/categories/([^/"]+)/delete"', client.get("/admin/categories").text)
        updated = client.post(f"/admin/categories/{category_id}/update", form={"csrf_token": csrf, "label": "Renamed Origin", "sort_order": "130", "active": "1"})
        self.assertEqual(updated.status, 303)
        self.assertIn("Renamed Origin", client.get("/admin/categories").text)
        removed = client.post(f"/admin/categories/{category_id}/delete", form={"csrf_token": csrf})
        self.assertEqual(removed.status, 303)
        settings = client.post(
            "/admin/settings",
            form={"csrf_token": csrf, "public_email": "hello@example.test", "public_whatsapp": "+441234567890", "business_email": "business@example.test"},
        )
        self.assertEqual(settings.status, 303)
        self.assertIn("hello@example.test", client.get("/contact").text)
        logout = client.post("/admin/logout", form={"csrf_token": csrf})
        self.assertEqual(logout.status, 303)
        self.assertEqual(client.get("/admin").status, 303)

    def test_upload_validation_xss_escaping_accessibility_and_performance(self):
        client = fresh_client()
        listing_id, _, _ = create_listing(client, title="<script>alert('xss')</script> raw hair")
        csrf = login(client)
        approve(client, listing_id, csrf)
        page = client.get("/marketplace")
        self.assertNotIn("<script>alert('xss')</script>", page.text)
        self.assertIn("&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;", page.text)
        self.assertIn('alt="Original abstract editorial artwork', client.get("/").text)
        self.assertIn('aria-label="Primary navigation"', page.text)
        self.assertIn('aria-current="page"', page.text)
        css = (ROOT / "static/css/site.css").read_text(encoding="utf-8")
        js = (ROOT / "static/js/site.js").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 620px)", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("data-image-input", js)
        self.assertIn("IntersectionObserver", js)
        self.assertLess((ROOT / "static/css/site.css").stat().st_size, 100_000)
        self.assertLess((ROOT / "static/js/site.js").stat().st_size, 30_000)
        self.assertNotIn("fonts.googleapis", css)
        self.assertNotIn("cdn.", js)
        # Admin routes are noindexed.
        self.assertIn("noindex, nofollow", client.get("/admin").header("X-Robots-Tag"))
        # Contact and report forms reject missing consent and keep values server-side.
        bad_contact = client.post(
            "/contact",
            form={"form_token": token(), "form_kind": "general", "inquiry_type": "general", "name": "A", "email": "bad", "message": "short", "reply_consent": ""},
        )
        self.assertEqual(bad_contact.status, 400)
        self.assertIn("Enter a valid email address", bad_contact.text)

    def test_seller_management_edit_and_withdraw(self):
        client = fresh_client()
        listing_id, manage_url, _ = create_listing(client)
        csrf = login(client)
        approve(client, listing_id, csrf)
        manage_path = manage_url.replace("https://shiva.test", "")
        self.assertIn("Natural black raw hair 55 cm", client.get("/marketplace").text)
        update = base_listing(form_token=token(), title="Edited factual listing", length_cm="61")
        edited = client.post(manage_path, form=update)
        self.assertEqual(edited.status, 303, edited.text[:1000])
        with db.get_db() as conn:
            row = conn.execute("SELECT status, published_at, length_cm FROM listings WHERE id = ?", (listing_id,)).fetchone()
        self.assertEqual(row["status"], "pending")
        self.assertIsNone(row["published_at"])
        self.assertEqual(row["length_cm"], 61)
        self.assertNotIn("Edited factual listing", client.get("/marketplace").text)
        withdrawn = client.post(manage_path + "/withdraw", form={"form_token": token()})
        self.assertEqual(withdrawn.status, 303)
        with db.get_db() as conn:
            status = conn.execute("SELECT status FROM listings WHERE id = ?", (listing_id,)).fetchone()["status"]
        self.assertEqual(status, "removed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
