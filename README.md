# DocuTrust

**Open document tools for PDF workflows.**

DocuTrust is an open-source web application for working with documents while
keeping selected PDF operations in the user's browser.

**Live app:** [https://dwndnt.github.io/DocuTrust/](https://dwndnt.github.io/DocuTrust/)

> **Development status: Beta / active development.** DocuTrust is not a
> production-ready or certified digital-signature service. Features, browser
> compatibility, and deployment guidance may change. Keep an original copy of
> important documents and independently verify every output.

| Project | Details |
| --- | --- |
| Release version | `1.0.0` |
| Maintainer / author | Dewan Dinata (`@dwndnt`) |
| Copyright year | 2026 |
| Project license | [GNU AGPL v3.0](./LICENSE) |

Unless a file or bundled component states otherwise, DocuTrust project code is
copyright © 2026 Dewan Dinata. Third-party components remain copyrighted by
their respective authors and are subject to their own license terms.

## Features and where processing happens

| Feature | Processing | GitHub Pages |
| --- | --- | --- |
| PDF signing | In the browser by default | Available |
| PDF compression | In the browser using Ghostscript WebAssembly | Available |
| PDF page organization | In the browser: merge, extract, reorder, delete, and rotate pages | Available |
| Document conversion | Flask application and LibreOffice | Not available |
| Signed-PDF verification | Flask application | Not available |

The static GitHub Pages build includes the localized home page, PDF signing
and compression, and page organization. These tools process files in the
visitor's browser, and the interface supports a saved light/dark theme
preference. Reordering or exporting a signed PDF can invalidate its existing
digital signatures. Conversion and PDF verification remain visible as
features in development, but need the Flask application and are not available
in that static build.

### Digital-signature trust

Signing creates a fresh, non-extractable ephemeral key in the browser and
embeds a cryptographic signature in the PDF. In normal client-side mode, the
PDF and private key are not uploaded to DocuTrust. The certificate is
self-signed: it can help a PDF reader detect changes to signed content, but it
does **not** establish the signer's real-world identity or provide a trusted
certificate authority chain. A reader may show the certificate as untrusted.
Do not treat this feature as a qualified or legally certified signing service.

The Flask-hosted UI has an optional server-signing fallback. Choosing that
fallback explicitly uploads the PDF to the configured DocuTrust server.
GitHub Pages does not offer this fallback.

### Conversion and compression limits

Document conversion can change layout, fonts, metadata, or other formatting.
LibreOffice cannot guarantee a pixel-perfect or metadata-identical conversion,
especially for complex or scanned PDFs. Review converted files before use.

Ghostscript rewrites PDFs during compression. Compression may change metadata
or PDF features and can invalidate existing signatures. Browser memory also
limits the size of files that can be processed. Keep the original and inspect
the compressed result before sharing it.

## Run the full application locally

### Requirements

- Python 3.11 or newer (the CI workflow uses Python 3.12)
- Node.js 22.13 or newer and npm
- LibreOffice for document conversion

PDF signing and compression use browser assets built by Node.js. The Flask
application serves the UI and provides server-side conversion and verification.

#### Windows PowerShell

```powershell
cd D:\doc_apps
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
npm ci
npm run build:signing
python app.py
```

Open [http://localhost:8501](http://localhost:8501). Stop the development
server with **Ctrl+C**.

If PowerShell prevents virtual-environment activation, allow it for the
current terminal session and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

#### macOS / Linux

```bash
cd doc_apps
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
npm ci
npm run build:signing
python app.py
```

Install LibreOffice separately if document conversion is needed. It is not
required for client-side PDF signing or compression.

## Static build and GitHub Pages

The published static site does not run Python or a DocuTrust backend for
visitors. Python and Node.js are used only by the build workflow; signing and
compression execute in the visitor's browser.

To build and preview the static site locally, install the project requirements
and signing assets, then generate the Pages output:

```powershell
cd D:\doc_apps
python -m pip install -r requirements.txt
npm ci
npm run build:signing
python -m scripts.build_static_site
python -m http.server 8000 --directory site
```

Open [http://localhost:8000](http://localhost:8000). The static preview server
is only serving files; it is not processing documents.

To publish, set the repository's GitHub Pages source to **GitHub Actions**.
The workflow in [`.github/workflows/pages-build.yml`](./.github/workflows/pages-build.yml)
builds and deploys the site from `main`. The CI and container workflow is
defined in [`.github/workflows/ci-deploy.yml`](./.github/workflows/ci-deploy.yml).

## Privacy and data handling

The GitHub Pages signing, page-organization, and compression tools process PDF
contents in the visitor's browser and do not upload those documents to the
DocuTrust application. The site stores the light/dark theme preference in the
browser's `localStorage`; it does not store PDF contents there.

GitHub provides the Pages hosting, so ordinary requests for the site and its
assets go to GitHub. See [GitHub's privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement)
for information about the hosting provider's data practices.

The separately hosted Flask application has server-side document conversion
and PDF verification. Using those features sends the selected document to the
server running that application. Its optional server-signing fallback also
sends a PDF only when the user explicitly chooses that option. For a
self-hosted instance, consult the instance operator about its data handling.

## Docker

The Docker image installs LibreOffice and runs the Flask application:

```bash
docker build -t docutrust .
docker run --rm -p 8501:8501 docutrust
```

Then open [http://localhost:8501](http://localhost:8501). The image definition
is in [`Dockerfile`](./Dockerfile).

## Languages

The interface includes:

- Bahasa Indonesia (`id`)
- English (`en`)
- Bahasa Melayu (`ms`)
- Simplified Chinese (`zh`)
- Myanmar (`my`)
- Vietnamese (`vi`)
- Khmer (`km`)
- Karo (`btx`)

## Open-source components and attribution

DocuTrust is distributed under the **GNU Affero General Public License,
version 3.0 (AGPL-3.0)**. See [`LICENSE`](./LICENSE) or the
[official license text](https://www.gnu.org/licenses/agpl-3.0.html). The
following table identifies major direct dependencies and notable bundled
components; it is not a complete inventory of transitive packages or base
operating-system packages. Their copyrights and license terms remain with
their respective authors. Retain the corresponding notices and meet the
applicable source and redistribution obligations when redistributing DocuTrust
or its builds.

| Component | Use in DocuTrust | License / attribution |
| --- | --- | --- |
| [Ghostscript](https://www.ghostscript.com/) WebAssembly assets | In-browser PDF compression | AGPL-3.0; source projects and local notice: [`docutrust/static/ghostscript/NOTICE.md`](./docutrust/static/ghostscript/NOTICE.md) |
| [PyMuPDF](https://pymupdf.readthedocs.io/) | Server-side PDF processing | GNU AGPL-3.0 or a commercial license from Artifex |
| [PDF.js](https://github.com/mozilla/pdf.js) | Browser PDF preview | Apache-2.0; bundled license: [`docutrust/static/pdfjs/LICENSE`](./docutrust/static/pdfjs/LICENSE) |
| [`@libpdf/core`](https://www.npmjs.com/package/@libpdf/core) | PDF edits and signature integration | MIT |
| [`@peculiar/x509`](https://www.npmjs.com/package/@peculiar/x509) | Browser certificate generation | MIT |
| [`reflect-metadata`](https://www.npmjs.com/package/reflect-metadata) | Runtime metadata support | Apache-2.0 |
| [esbuild](https://esbuild.github.io/) | Browser-asset build tool | MIT |
| [Pillow](https://pillow.readthedocs.io/) | Image handling | MIT-CMU |
| [pyHanko](https://github.com/MatthiasValvekens/pyHanko) | Server-side PDF signing and validation | MIT |
| [pyHanko-certvalidator](https://pypi.org/project/pyhanko-certvalidator/) | Certificate validation support | MIT |
| [Flask](https://github.com/pallets/flask) | Web application framework | BSD-3-Clause |
| [Gunicorn](https://gunicorn.org/) | Production WSGI server | MIT |
| [LibreOffice](https://www.libreoffice.org/) | Document conversion in the Flask deployment | MPL-2.0; installed as an external system package |
| [Poppler](https://poppler.freedesktop.org/) utilities | Included as a system package in the Docker image | GPL-2.0; see the upstream [COPYING file](https://gitlab.freedesktop.org/poppler/poppler/-/blob/master/COPYING) |

Additional bundled JavaScript notices are recorded in
[`docutrust/static/sign-client.bundle.js.LEGAL.txt`](./docutrust/static/sign-client.bundle.js.LEGAL.txt).
PDF.js also includes separately licensed fonts, CMaps, and WebAssembly
components; their notices are distributed with the corresponding files in
[`docutrust/static/pdfjs/`](./docutrust/static/pdfjs/).
The Docker image installs system packages, including LibreOffice and Poppler
utilities. When redistributing the image, review and provide the license and
source notices for those packages and their transitive dependencies as
required by their respective licenses.

Ghostscript WebAssembly assets are based on work from
[palpfiction/pdf-compressor](https://github.com/palpfiction/pdf-compressor),
[laurentmmeyer/ghostscript-pdf-compress.wasm](https://github.com/laurentmmeyer/ghostscript-pdf-compress.wasm),
and [ochachacha/ps-wasm](https://github.com/ochachacha/ps-wasm). See the
repository's Ghostscript notice for details. Consult each upstream project's
license and notices before redistributing or modifying its components.

## Development and contributions

DocuTrust is an early-stage open-source project. Contributions, issue reports,
and feedback are welcome. Before opening a pull request, run the checks relevant
to your changes:

```bash
npm run test:signing
python -m compileall -q app.py docutrust scripts tests
```

The CI workflow also runs PDF signature and tamper-detection checks and builds
the Docker image. Please include clear reproduction steps when reporting a
problem, and do not attach confidential documents.

## Disclaimer

DocuTrust is provided under its open-source license and without a guarantee
that a particular conversion, compression result, signature, or validation
outcome is suitable for a legal, regulatory, or business requirement. Verify
important documents with software and trust providers appropriate to your
jurisdiction and use case.
