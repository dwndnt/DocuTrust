import unittest

from docutrust.app import app
from docutrust.i18n import SUPPORTED_LOCALES, translate
from scripts.build_static_site import build_compress_page, build_home_page, build_sign_page


class HomeLanguageTests(unittest.TestCase):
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
                self.assertEqual(html.count(translate(locale, "in_development")), 2)
                self.assertIn('aria-disabled="true"', html)
                self.assertNotIn('href="/convert"', html)
                self.assertNotIn('href="/verify"', html)
                self.assertNotIn('<form class="language-picker"', html)

    def test_beta_status_is_visible_on_both_available_tools(self):
        for locale in SUPPORTED_LOCALES:
            with self.subTest(locale=locale):
                for path in ("/sign", "/compress"):
                    response = self.client.get(f"{path}?lang={locale}")
                    self.assertIn(translate(locale, "beta"), response.get_data(as_text=True))

    def test_static_language_picker_navigates_to_matching_pages(self):
        home = build_home_page("en", "../", "../")
        compression = build_compress_page(self.client, "en", "../../", "../")

        self.assertIn("window.location.href='../'+this.value+'/'", home)
        self.assertIn("window.location.href='../'+this.value+'/'", compression)
        self.assertIn('href="../compress/"', home)
        sign = build_sign_page("en", "../../", "../")
        self.assertIn("window.location.href='../'+this.value+'/'", sign)


if __name__ == "__main__":
    unittest.main()
