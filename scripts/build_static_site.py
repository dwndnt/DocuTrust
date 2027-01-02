import shutil
from pathlib import Path

from docutrust.app import app
from flask import render_template
from docutrust.i18n import SUPPORTED_LOCALES


ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = ROOT / "docutrust"
OUTPUT = ROOT / "site"


def build_home_page(locale, relative_root, language_switch_prefix):
    with app.test_request_context(f"/?lang={locale}"):
        html = render_template(
            "home.html",
            app_name="DocuTrust",
            app_version="1.0.0",
            app_author="Dewan Dinata",
            app_handle="@dwndnt",
            app_year="2026",
            language_switch_prefix=language_switch_prefix,
            language_switch_suffix="/",
        )
    html = html.replace('href="/"', f'href="{relative_root}"')
    html = html.replace('href="/sign"', f'href="{relative_root}sign/"')
    html = html.replace('href="/organize"', f'href="{relative_root}organize/"')
    html = html.replace('href="/compress"', f'href="{relative_root}compress/"')
    html = html.replace('href="/docs"', f'href="{relative_root}docs/"')
    html = html.replace('href="/static/', f'href="{relative_root}static/')
    html = html.replace('src="/static/', f'src="{relative_root}static/')
    return html


def build_compress_page(client, locale, relative_root, language_switch_prefix):
    response = client.get(f"/compress?lang={locale}")
    if response.status_code != 200:
        raise RuntimeError(f"Failed to render compression page for locale {locale}.")
    html = response.get_data(as_text=True)
    html = html.replace('href="/"', f'href="{relative_root}"')
    html = html.replace('href="/sign"', f'href="{relative_root}sign/"')
    html = html.replace('href="/static/', f'href="{relative_root}static/')
    html = html.replace('src="/static/', f'src="{relative_root}static/')
    html = html.replace(
        "window.location.href='/set-language/'+this.value",
        f"window.location.href='{language_switch_prefix}'+this.value+'/'",
    )
    return html


def build_sign_page(locale, relative_root, language_switch_prefix):
    with app.test_request_context(f"/sign?lang={locale}"):
        html = render_template(
            "sign.html",
            signing_bundle_available=True,
            server_fallback_available=False,
            static_root=f"{relative_root}static/",
            language_switch_prefix=language_switch_prefix,
            language_switch_suffix="/",
        )
    html = html.replace('href="/"', f'href="{relative_root}"')
    html = html.replace('href="/static/', f'href="{relative_root}static/')
    html = html.replace('src="/static/', f'src="{relative_root}static/')
    return html


def build_docs_page(locale, relative_root, language_switch_prefix):
    with app.test_request_context(f"/docs?lang={locale}"):
        html = render_template(
            "docs.html",
            app_name="DocuTrust",
            app_version="1.0.0",
            app_author="Dewan Dinata",
            app_handle="@dwndnt",
            app_year="2026",
            language_switch_prefix=language_switch_prefix,
            language_switch_suffix="/",
        )
    html = html.replace('href="/"', f'href="{relative_root}"')
    html = html.replace('href="/static/', f'href="{relative_root}static/')
    html = html.replace('src="/static/', f'src="{relative_root}static/')
    html = html.replace('href="/docs"', f'href="{relative_root}docs/')
    html = html.replace('href="/sign"', f'href="{relative_root}sign/"')
    html = html.replace('href="/organize"', f'href="{relative_root}organize/"')
    html = html.replace('href="/compress"', f'href="{relative_root}compress/"')
    return html


def build_organize_page(client, locale, relative_root, language_switch_prefix):
    response = client.get(f"/organize?lang={locale}")
    if response.status_code != 200:
        raise RuntimeError(f"Failed to render PDF organization page for locale {locale}.")
    html = response.get_data(as_text=True)
    html = html.replace('href="/"', f'href="{relative_root}"')
    html = html.replace('href="/static/', f'href="{relative_root}static/')
    html = html.replace('src="/static/', f'src="{relative_root}static/')
    html = html.replace(
        'window.DOCUTRUST_STATIC_ROOT="/static/"',
        f'window.DOCUTRUST_STATIC_ROOT="{relative_root}static/"',
    )
    html = html.replace(
        "window.location.href='/set-language/'+this.value",
        f"window.location.href='{language_switch_prefix}'+this.value+'/'",
    )
    return html


def main():
    if not (APP_ROOT / "static" / "sign-client.bundle.js").is_file():
        raise RuntimeError("Run `npm run build:signing` before building the static site.")

    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "static").mkdir(exist_ok=True)
    client = app.test_client()

    (OUTPUT / "index.html").write_text(
        build_home_page("id", "./", "./"),
        encoding="utf-8",
    )
    for locale in SUPPORTED_LOCALES:
        locale_dir = OUTPUT / locale
        locale_dir.mkdir(exist_ok=True)
        (locale_dir / "index.html").write_text(
            build_home_page(locale, "../", "../"),
            encoding="utf-8",
        )

    compress_root = OUTPUT / "compress"
    compress_root.mkdir(exist_ok=True)
    (compress_root / "index.html").write_text(
        build_compress_page(client, "id", "../", "./"),
        encoding="utf-8",
    )
    for locale in SUPPORTED_LOCALES:
        locale_dir = compress_root / locale
        locale_dir.mkdir(exist_ok=True)
        (locale_dir / "index.html").write_text(
            build_compress_page(client, locale, "../../", "../"),
            encoding="utf-8",
        )

    organize_root = OUTPUT / "organize"
    organize_root.mkdir(exist_ok=True)
    (organize_root / "index.html").write_text(
        build_organize_page(client, "id", "../", "./"),
        encoding="utf-8",
    )
    for locale in SUPPORTED_LOCALES:
        locale_dir = organize_root / locale
        locale_dir.mkdir(exist_ok=True)
        (locale_dir / "index.html").write_text(
            build_organize_page(client, locale, "../../", "../"),
            encoding="utf-8",
        )

    sign_root = OUTPUT / "sign"
    sign_root.mkdir(exist_ok=True)
    (sign_root / "index.html").write_text(
        build_sign_page("id", "../", "./"),
        encoding="utf-8",
    )
    for locale in SUPPORTED_LOCALES:
        locale_dir = sign_root / locale
        locale_dir.mkdir(exist_ok=True)
        (locale_dir / "index.html").write_text(
            build_sign_page(locale, "../../", "../"),
            encoding="utf-8",
        )

    docs_root = OUTPUT / "docs"
    docs_root.mkdir(exist_ok=True)
    (docs_root / "index.html").write_text(
        build_docs_page("id", "../", "./"),
        encoding="utf-8",
    )
    for locale in SUPPORTED_LOCALES:
        locale_dir = docs_root / locale
        locale_dir.mkdir(exist_ok=True)
        (locale_dir / "index.html").write_text(
            build_docs_page(locale, "../../", "../"),
            encoding="utf-8",
        )

    static_dir = OUTPUT / "static"
    for filename in (
        "app.css",
        "analytics.js",
        "analytics-dashboard.js",
        "compress.js",
        "organize.js",
        "sign.js",
        "theme.js",
        "sign-client.bundle.js",
        "sign-client.bundle.js.LEGAL.txt",
        "docutrust-logo.svg",
        "favicon.svg",
        "site.webmanifest",
    ):
        shutil.copy2(APP_ROOT / "static" / filename, static_dir / filename)
    shutil.copytree(
        APP_ROOT / "static" / "pdfjs",
        static_dir / "pdfjs",
        dirs_exist_ok=True,
    )
    shutil.copytree(
        APP_ROOT / "static" / "ghostscript",
        static_dir / "ghostscript",
        dirs_exist_ok=True,
    )
    shutil.copy2(ROOT / "LICENSE", OUTPUT / "LICENSE")


if __name__ == "__main__":
    main()
