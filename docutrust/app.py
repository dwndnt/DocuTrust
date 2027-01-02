import base64
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import datetime
import sqlite3
import secrets
from PIL import Image

import fitz
from flask import Flask, jsonify, redirect, render_template, request, send_file, session
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from .i18n import SUPPORTED_LOCALES, get_locale, translate

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024

APP_NAME = "DocuTrust"
APP_VERSION = "1.0.0"
APP_AUTHOR = "Dewan Dinata"
APP_HANDLE = "@dwndnt"
APP_YEAR = "2026"
ANALYTICS_PASSWORD = os.environ.get("DOCUTRUST_ANALYTICS_PASSWORD", "docu123")
ANALYTICS_EVENTS = {
    "page_view",
    "pdf_sign_open",
    "pdf_sign_success",
    "pdf_compress_open",
    "pdf_compress_success",
    "pdf_compress_error",
}

app.secret_key = os.environ.get("DOCUTRUST_SECRET_KEY", "docutrust-dev-change-me")


def analytics_db_path():
    return Path(os.environ.get("DOCUTRUST_ANALYTICS_DB", Path(app.instance_path) / "analytics.db"))


def analytics_connect():
    db_path = analytics_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_analytics_db():
    with analytics_connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS analytics_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event TEXT NOT NULL,
                visitor_key TEXT NOT NULL DEFAULT '',
                occurred_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_analytics_event_time ON analytics_events(event, occurred_at)"
        )


def record_analytics_event(event, visitor_key=""):
    if event not in ANALYTICS_EVENTS:
        return False
    clean_visitor_key = "".join(
        char for char in str(visitor_key or "")[:36] if char.isalnum() or char == "-"
    )
    with analytics_connect() as connection:
        connection.execute(
            "INSERT INTO analytics_events(event, visitor_key, occurred_at) VALUES (?, ?, ?)",
            (event, clean_visitor_key, datetime.datetime.now(datetime.timezone.utc).isoformat()),
        )
    return True


init_analytics_db()


@app.context_processor
def inject_i18n():
    locale = get_locale()
    return {
        "locale": locale,
        "languages": SUPPORTED_LOCALES,
        "t": lambda key: translate(locale, key),
        "language_switch_prefix": "/set-language/",
        "language_switch_suffix": "",
        "goatcounter_url": os.environ.get(
            "DOCUTRUST_GOATCOUNTER_URL",
            "https://dwndnt.goatcounter.com/count",
        ),
    }


@app.get("/set-language/<locale>")
def set_language(locale):
    if locale not in SUPPORTED_LOCALES:
        locale = "id"
    response = redirect(request.referrer or "/")
    response.set_cookie("docutrust_lang", locale, max_age=31536000, httponly=False, samesite="Lax")
    return response


def executable_path(*names):
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    roots = [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")]
    for root in filter(None, roots):
        for relative in (
            "LibreOffice/program/soffice.exe",
            "Programs/LibreOffice/program/soffice.exe",
        ):
            candidate = Path(root) / relative
            if candidate.exists():
                return str(candidate)
    return None


def convert_file(source, target_format):
    libreoffice = executable_path("libreoffice", "soffice")
    if not libreoffice:
        raise RuntimeError("LibreOffice belum terpasang.")
    with tempfile.TemporaryDirectory() as out_dir:
        result = subprocess.run(
            [libreoffice, "--headless", "--convert-to", target_format, "--outdir", out_dir, str(source)],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr or "Konversi gagal.")
        outputs = list(Path(out_dir).iterdir())
        if not outputs:
            raise RuntimeError("Tidak ada file hasil konversi.")
        data = outputs[0].read_bytes()
        return data, outputs[0].name


@app.get("/")
def home():
    return render_template("home.html", app_name=APP_NAME, app_version=APP_VERSION, app_author=APP_AUTHOR, app_handle=APP_HANDLE, app_year=APP_YEAR)


@app.get("/convert")
def convert_page():
    return render_template("convert.html", app_name=APP_NAME, app_version=APP_VERSION, app_author=APP_AUTHOR, app_handle=APP_HANDLE, app_year=APP_YEAR)


@app.get("/docs")
def docs_page():
    return render_template("docs.html", app_name=APP_NAME, app_version=APP_VERSION, app_author=APP_AUTHOR, app_handle=APP_HANDLE, app_year=APP_YEAR)


@app.get("/compress")
def compress_page():
    return render_template("compress.html", app_name=APP_NAME, app_version=APP_VERSION, app_author=APP_AUTHOR, app_handle=APP_HANDLE, app_year=APP_YEAR)


@app.get("/organize")
def organize_page():
    return render_template(
        "organize.html",
        app_name=APP_NAME,
        app_version=APP_VERSION,
        app_author=APP_AUTHOR,
        app_handle=APP_HANDLE,
        app_year=APP_YEAR,
        organizer_available=(Path(app.static_folder) / "sign-client.bundle.js").is_file(),
        static_root="/static/",
    )


@app.get("/sign")
def sign_page():
    signing_bundle_available = (Path(app.static_folder) / "sign-client.bundle.js").is_file()
    return render_template(
        "sign.html",
        app_name=APP_NAME,
        app_version=APP_VERSION,
        app_author=APP_AUTHOR,
        app_handle=APP_HANDLE,
        app_year=APP_YEAR,
        signing_bundle_available=signing_bundle_available,
        server_fallback_available=True,
        static_root="/static/",
        language_switch_prefix="/set-language/",
        language_switch_suffix="",
    )


@app.get("/verify")
def verify_page():
    return render_template("verify.html", app_name=APP_NAME, app_version=APP_VERSION, app_author=APP_AUTHOR, app_handle=APP_HANDLE, app_year=APP_YEAR)


@app.post("/api/convert")
def api_convert():
    uploaded = request.files.get("file")
    target = request.form.get("target")
    if not uploaded or not target:
        return jsonify(error="File dan format tujuan diperlukan."), 400
    suffix = Path(uploaded.filename).suffix.lower()
    if suffix not in (".doc", ".docx", ".odt", ".ppt", ".pptx", ".xls", ".xlsx", ".pdf"):
        return jsonify(error="Format file tidak didukung."), 400
    with tempfile.TemporaryDirectory() as td:
        source = Path(td) / uploaded.filename
        uploaded.save(source)
        try:
            data, name = convert_file(source, target)
        except Exception as exc:
            return jsonify(error=str(exc)), 400
    return send_file(io.BytesIO(data), as_attachment=True, download_name=name)


@app.post("/api/pdf/info")
def pdf_info():
    uploaded = request.files.get("file")
    if not uploaded:
        return jsonify(error="Unggah PDF terlebih dahulu."), 400
    try:
        doc = fitz.open(stream=uploaded.read(), filetype="pdf")
        return jsonify(pages=len(doc), widths=[page.rect.width for page in doc], heights=[page.rect.height for page in doc])
    except Exception as exc:
        return jsonify(error=f"PDF tidak dapat dibaca: {exc}"), 400


@app.post("/api/pdf/page")
def pdf_page():
    uploaded = request.files.get("file")
    page_number = int(request.form.get("page", 1)) - 1
    scale = float(request.form.get("scale", 1.25))
    if not uploaded:
        return jsonify(error="Unggah PDF terlebih dahulu."), 400
    try:
        doc = fitz.open(stream=uploaded.read(), filetype="pdf")
        if page_number < 0 or page_number >= len(doc):
            return jsonify(error="Halaman tidak tersedia."), 400
        page = doc[page_number]
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        image = base64.b64encode(pix.tobytes("jpg", jpg_quality=92)).decode("ascii")
        return jsonify(image=f"data:image/jpeg;base64,{image}", width=pix.width, height=pix.height)
    except Exception as exc:
        return jsonify(error=f"Preview gagal: {exc}"), 400


@app.post("/api/sign")
def sign_pdf():
    pdf = request.files.get("pdf")
    signature = request.files.get("signature")
    if not pdf:
        return jsonify(error="PDF diperlukan."), 400
    signer_name = request.form.get("name", "")
    try:
        placements = __import__("json").loads(request.form.get("placements", "[]"))
    except Exception:
        return jsonify(error="Daftar posisi tanda tangan tidak valid."), 400
    try:
        text_fields = __import__("json").loads(request.form.get("text_fields", "[]"))
    except Exception:
        text_fields = []
    if not placements and not text_fields:
        return jsonify(error="Tambahkan minimal satu tanda tangan atau teks."), 400
    if signature is not None and not placements:
        return jsonify(error="Tambahkan minimal satu posisi untuk tanda tangan."), 400

    try:
        from pyhanko.sign import fields, signers
        from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
        from pyhanko.sign.fields import SigSeedSubFilter
        from pyhanko.stamp import NoOpStampStyle

        pdf_bytes = pdf.read()
        source_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        visual_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        signature_bytes = None
        if signature:
            raw_signature = signature.read()
            with Image.open(io.BytesIO(raw_signature)) as signature_image:
                signature_rgba = signature_image.convert("RGBA")
                alpha = signature_rgba.getchannel("A")
                bbox = alpha.getbbox()
                if bbox is None:
                    return jsonify(error="Gambar tanda tangan kosong atau tidak berisi goresan."), 400
                signature_rgba = signature_rgba.crop(bbox)
                normalized_signature = io.BytesIO()
                signature_rgba.save(normalized_signature, format="PNG")
                signature_bytes = normalized_signature.getvalue()
        normalized_placements = []
        for text_field in text_fields:
            page_number = max(0, int(text_field["page"]) - 1)
            if page_number >= len(visual_doc):
                continue
            page = visual_doc[page_number]
            pw, ph = page.rect.width, page.rect.height
            x0 = pw * float(text_field["x"]) / 100
            y0 = ph * float(text_field["y"]) / 100
            font_size = float(text_field["size"])
            color_hex = str(text_field["color"]).lstrip("#")
            color = tuple(int(color_hex[i:i+2], 16) / 255 for i in (0, 2, 4))
            page.insert_textbox(
                fitz.Rect(x0, y0, pw - 18, ph - 18),
                str(text_field["text"]),
                fontsize=font_size,
                fontname="helv",
                color=color,
                overlay=True,
            )
        for placement in placements:
            page_number = max(0, int(placement["page"]) - 1)
            if page_number >= len(visual_doc):
                return jsonify(error="Satu posisi mengarah ke halaman yang tidak tersedia."), 400
            page = visual_doc[page_number]
            pw, ph = page.rect.width, page.rect.height
            box_w = pw * float(placement["width"]) / 100
            box_h = ph * float(placement["height"]) / 100
            x0 = pw * float(placement["x"]) / 100
            y_top = ph * float(placement["y"]) / 100
            y0 = ph - y_top - box_h
            if signature_bytes:
                page.insert_image(
                    fitz.Rect(x0, y_top, x0 + box_w, y_top + box_h),
                    stream=signature_bytes,
                    keep_proportion=True,
                    overlay=True,
                )
            normalized_placements.append((page_number, x0, y0, x0 + box_w, y0 + box_h))
        if not normalized_placements:
                normalized_placements.append((0, 0, 0, 1, 1))
        signed_input = visual_doc.tobytes()
        visual_doc.close()
        source_doc.close()

        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        common_name = signer_name.strip() or "Ephemeral PAdES Signer"
        subject_name = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, common_name),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, APP_NAME),
        ])
        certificate = (
            x509.CertificateBuilder()
            .subject_name(subject_name)
            .issuer_name(subject_name)
            .public_key(private_key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5))
            .not_valid_after(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=365))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .sign(private_key, hashes.SHA256())
        )
        key_pem = private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
        cert_pem = certificate.public_bytes(serialization.Encoding.PEM)
        with tempfile.NamedTemporaryFile(suffix=".key", delete=False) as key_file:
            key_file.write(key_pem)
            key_path = key_file.name
        with tempfile.NamedTemporaryFile(suffix=".pem", delete=False) as cert_file:
            cert_file.write(cert_pem)
            cert_path = cert_file.name
        try:
            signer = signers.SimpleSigner.load(
                key_file=key_path,
                cert_file=cert_path,
            )
        finally:
            os.unlink(key_path)
            os.unlink(cert_path)

        current_input = signed_input
        for index, (page_number, x0, y0, x1, y1) in enumerate(normalized_placements, start=1):
            field_name = f"DocuTrustPAdES_{index}"
            writer = IncrementalPdfFileWriter(io.BytesIO(current_input))
            fields.append_signature_field(
                writer,
                fields.SigFieldSpec(
                    sig_field_name=field_name,
                    combine_annotation=False,
                    empty_field_appearance=False,
                ),
            )
            output = io.BytesIO()
            pdf_signer = signers.PdfSigner(
                signers.PdfSignatureMetadata(
                    field_name=field_name,
                    name=common_name,
                    reason=f"Signed through {APP_NAME}",
                    subfilter=SigSeedSubFilter.PADES,
                ),
                signer=signer,
                stamp_style=NoOpStampStyle(border_width=0, background_opacity=0),
            )
            pdf_signer.sign_pdf(writer, existing_fields_only=True, output=output)
            current_input = output.getvalue()

        record_analytics_event("pdf_sign_success")
        return send_file(
            io.BytesIO(current_input),
            as_attachment=True,
            download_name="signed-" + pdf.filename,
            mimetype="application/pdf",
        )
    except Exception as exc:
        return jsonify(error=f"Penandatanganan gagal: {exc}"), 400


@app.post("/api/verify")
def verify_pdf():
    uploaded = request.files.get("file")
    if not uploaded:
        return jsonify(error="Unggah PDF yang akan diperiksa."), 400
    try:
        from pyhanko.pdf_utils.reader import PdfFileReader
        from pyhanko.sign.validation import validate_pdf_signature

        reader = PdfFileReader(io.BytesIO(uploaded.read()), strict=False)
        signatures = reader.embedded_signatures
        if not signatures:
            return jsonify(valid=False, signed=False, signatures=0, summary="Tidak ada tanda tangan digital PAdES pada dokumen.")

        results = []
        for signature in signatures:
            status = validate_pdf_signature(signature)
            modification = getattr(status, "modification_level", None)
            modification_name = getattr(modification, "name", str(modification))
            results.append({
                "name": getattr(status, "signer_reported_dt", None),
                "cryptographically_valid": bool(getattr(status, "intact", False)),
                "trusted": bool(getattr(status, "trusted", False)),
                "valid": bool(getattr(status, "intact", False)) and not (
                    "MODIFIED" in modification_name.upper() or "TAMPER" in modification_name.upper()
                ),
                "tampered": "MODIFIED" in modification_name.upper() or "TAMPER" in modification_name.upper(),
                "modification_level": modification_name,
                "summary": status.summary(),
            })
        all_valid = bool(results) and all(result["valid"] for result in results)
        tampered = any(result["tampered"] for result in results)
        return jsonify(
            valid=all_valid and not tampered,
            signed=True,
            signatures=len(results),
            tampered=tampered,
            results=results,
            summary="Tanda tangan valid dan dokumen tidak berubah." if all_valid and not tampered else "Tanda tangan tidak valid atau dokumen telah berubah.",
        )
    except Exception as exc:
        return jsonify(valid=False, signed=False, signatures=0, summary=f"Pemeriksaan gagal: {exc}"), 400


@app.get("/api/version")
def app_version():
    return jsonify(
        name=APP_NAME,
        version=APP_VERSION,
        author=APP_AUTHOR,
        handle=APP_HANDLE,
        year=APP_YEAR,
    )


@app.get("/api/health")
def health():
    return jsonify(status="ok", app=APP_NAME, version=APP_VERSION)


@app.post("/api/analytics/event")
def api_analytics_event():
    payload = request.get_json(silent=True) or {}
    event = str(payload.get("event") or "")
    if not record_analytics_event(event, payload.get("visitor_key")):
        return jsonify(error="Event analytics tidak valid."), 400
    return jsonify(ok=True)


@app.get("/analytics")
def analytics_page():
    if not session.get("docutrust_analytics_authenticated"):
        return render_template("analytics_login.html")
    return render_template("analytics.html")


@app.post("/analytics")
def analytics_login():
    password = request.form.get("password", "")
    if secrets.compare_digest(password, ANALYTICS_PASSWORD):
        session["docutrust_analytics_authenticated"] = True
        return redirect("/analytics")
    return render_template("analytics_login.html", error="Password salah."), 401


@app.post("/analytics/logout")
def analytics_logout():
    session.pop("docutrust_analytics_authenticated", None)
    return redirect("/analytics")


@app.get("/api/analytics/stats")
def api_analytics_stats():
    if not session.get("docutrust_analytics_authenticated"):
        return jsonify(error="Autentikasi diperlukan."), 401

    days = request.args.get("days", "30")
    if days not in ("7", "30", "365", "all"):
        days = "30"

    cutoff = None
    if days != "all":
        cutoff = (
            datetime.datetime.now(datetime.timezone.utc)
            - datetime.timedelta(days=int(days))
        ).isoformat()

    with analytics_connect() as connection:
        if cutoff:
            rows = connection.execute(
                "SELECT event, COUNT(*) AS count FROM analytics_events WHERE occurred_at >= ? GROUP BY event",
                (cutoff,),
            ).fetchall()
            daily_rows = connection.execute(
                """
                SELECT substr(occurred_at, 1, 10) AS day, event, COUNT(*) AS count
                FROM analytics_events
                WHERE occurred_at >= ?
                GROUP BY day, event
                ORDER BY day ASC
                """,
                (cutoff,),
            ).fetchall()
            visitor_row = connection.execute(
                """
                SELECT COUNT(DISTINCT visitor_key) AS count
                FROM analytics_events
                WHERE occurred_at >= ? AND visitor_key != ''
                """,
                (cutoff,),
            ).fetchone()
        else:
            rows = connection.execute(
                "SELECT event, COUNT(*) AS count FROM analytics_events GROUP BY event"
            ).fetchall()
            daily_rows = connection.execute(
                """
                SELECT substr(occurred_at, 1, 10) AS day, event, COUNT(*) AS count
                FROM analytics_events
                GROUP BY day, event
                ORDER BY day ASC
                """
            ).fetchall()
            visitor_row = connection.execute(
                """
                SELECT COUNT(DISTINCT visitor_key) AS count
                FROM analytics_events
                WHERE visitor_key != ''
                """
            ).fetchone()

    counts = {event: 0 for event in ANALYTICS_EVENTS}
    for row in rows:
        counts[row["event"]] = row["count"]

    daily = {}
    for row in daily_rows:
        day = daily.setdefault(row["day"], {event: 0 for event in ANALYTICS_EVENTS})
        day[row["event"]] = row["count"]

    return jsonify(
        days=days,
        counts=counts,
        daily=[{"day": day, **values} for day, values in daily.items()],
        unique_visitors=visitor_row["count"] if visitor_row else 0,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8501, debug=False)
