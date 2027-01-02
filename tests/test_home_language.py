import unittest
import os
import tempfile

from docutrust.app import app, init_analytics_db
from docutrust.i18n import SUPPORTED_LOCALES, translate
from scripts.build_static_site import (
    build_compress_page,
    build_home_page,
    build_organize_page,
    build_sign_page,
    build_docs_page,
)


class HomeLanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analytics_directory = tempfile.TemporaryDirectory()
        cls.previous_analytics_db = os.environ.get("DOCUTRUST_ANALYTICS_DB")
        os.environ["DOCUTRUST_ANALYTICS_DB"] = os.path.join(
            cls.analytics_directory.name, "analytics.db"
        )
        init_analytics_db()

    @classmethod
    def tearDownClass(cls):
        if cls.previous_analytics_db is None:
            os.environ.pop("DOCUTRUST_ANALYTICS_DB", None)
        else:
            os.environ["DOCUTRUST_ANALYTICS_DB"] = cls.previous_analytics_db
        cls.analytics_directory.cleanup()

    def setUp(self):
        self.client = app.test_client()

    def test_language_selection_sets_cookie_and_updates_home(self):
        response = self.client.get("/set-language/en", headers={"Referer": "/"})

        self.assertEqual(response.status_code, 302)
        self.assertIn("docutrust_lang=en", response.headers["Set-Cookie"])
        self.assertIn("All document tasks, in one place.", self.client.get("/").get_data(as_text=True))

    def test_home_shows_feature_states_in_every_locale(self):
        for locale in SUPPORTED_LOCALES:
            with self.subTest(locale=locale):
                response = self.client.get(f"/?lang={locale}")
                html = response.get_data(as_text=True)
                self.assertIn(translate(locale, "beta"), html)
                self.assertEqual(html.count('class="tool-status status-development"'), 2)
                self.assertIn('aria-disabled="true"', html)
                self.assertIn('href="/organize"', html)
                self.assertIn(translate(locale, "organize"), html)
                self.assertNotIn('href="/convert"', html)
                self.assertNotIn('href="/verify"', html)
                self.assertNotIn('<form class="language-picker"', html)

    def test_homepage_explains_privacy_availability_and_support_links_in_every_locale(self):
        for locale in SUPPORTED_LOCALES:
            with self.subTest(locale=locale):
                html = self.client.get(f"/?lang={locale}").get_data(as_text=True)
                for key in (
                    "privacy_value",
                    "upload_value",
                    "open_source_value",
                    "available_tools",
                    "roadmap_title",
                    "how_title",
                    "faq_title",
                    "privacy_link",
                ):
                    self.assertIn(translate(locale, key), html)
                self.assertEqual(html.count("<details class=\"faq-item\">"), 4)
                self.assertIn("https://github.com/dwndnt/DocuTrust/issues", html)
                self.assertIn("https://www.instagram.com/dwndnt/", html)
                self.assertIn('href="/docs"', html)

    def test_beta_status_is_visible_on_both_available_tools(self):
        for locale in SUPPORTED_LOCALES:
            with self.subTest(locale=locale):
                for path in ("/sign", "/compress", "/organize"):
                    response = self.client.get(f"{path}?lang={locale}")
                    self.assertIn(translate(locale, "beta"), response.get_data(as_text=True))

    def test_organize_page_is_available_in_every_locale(self):
        for locale in SUPPORTED_LOCALES:
            with self.subTest(locale=locale):
                response = self.client.get(f"/organize?lang={locale}")
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn('id="pdfFiles"', html)
                self.assertIn('data-theme-toggle', html)
                self.assertIn(translate(locale, "organize_choose_files"), html)

    def test_compression_page_does_not_link_to_signature_positioning(self):
        html = self.client.get("/compress").get_data(as_text=True)
        self.assertNotIn('class="topbar-tool-link"', html)
        self.assertNotIn(translate("id", "sign_title"), html)

    def test_docs_page_is_available_in_every_locale(self):
        for locale in SUPPORTED_LOCALES:
            with self.subTest(locale=locale):
                response = self.client.get(f"/docs?lang={locale}")
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn(translate(locale, "docs_title"), html)
                self.assertIn('id="overview"', html)
                self.assertIn('id="architecture"', html)
                self.assertIn('id="pages"', html)
                self.assertIn('id="processing"', html)
                self.assertIn('id="deployment"', html)
                self.assertIn('id="limits"', html)

    def test_analytics_requires_password_and_records_events(self):
        protected = self.client.get("/api/analytics/stats")
        self.assertEqual(protected.status_code, 401)

        login = self.client.post("/analytics", data={"password": "docu123"})
        self.assertEqual(login.status_code, 302)

        event = self.client.post(
            "/api/analytics/event",
            json={"event": "pdf_compress_success", "visitor_key": "visitor-123"},
        )
        self.assertEqual(event.status_code, 200)

        stats = self.client.get("/api/analytics/stats?days=30")
        self.assertEqual(stats.status_code, 200)
        data = stats.get_json()
        self.assertEqual(data["counts"]["pdf_compress_success"], 1)
        self.assertEqual(data["unique_visitors"], 1)

    def test_analytics_rejects_unknown_event_and_wrong_password(self):
        bad_event = self.client.post(
            "/api/analytics/event",
            json={"event": "not_a_real_event"},
        )
        self.assertEqual(bad_event.status_code, 400)

        login = self.client.post("/analytics", data={"password": "wrong"})
        self.assertEqual(login.status_code, 401)

    def test_static_language_picker_navigates_to_matching_pages(self):
        home = build_home_page("en", "../", "../")
        compression = build_compress_page(self.client, "en", "../../", "../")

        self.assertIn("window.location.href='../'+this.value+'/'", home)
        self.assertIn("window.location.href='../'+this.value+'/'", compression)
        self.assertIn('href="../compress/"', home)
        self.assertIn('href="../organize/"', home)
        self.assertIn('href="../docs/"', home)
        sign = build_sign_page("en", "../../", "../")
        self.assertIn("window.location.href='../'+this.value+'/'", sign)
        organize = build_organize_page(self.client, "en", "../../", "../")
        self.assertIn("window.location.href='../'+this.value+'/'", organize)
        self.assertIn('src="../../static/organize.js"', organize)
        self.assertIn('window.DOCUTRUST_STATIC_ROOT="../../static/"', organize)
        docs = build_docs_page("en", "../../", "../")
        self.assertIn("Technical documentation", docs)
        self.assertIn('src="../../static/theme.js"', docs)


if __name__ == "__main__":
    unittest.main()
