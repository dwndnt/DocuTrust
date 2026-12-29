# DocuTrust

Versi rilis: **1.0.0**  
Pembuatan: **2026**  
Dibuat oleh: **Dewan Dinata (@dwndnt)**

Open-source document conversion, PDF tools, and digital signing MVP.

## Run locally

Requirements: Python 3.11+, LibreOffice, and Ghostscript.

```bash
python -m pip install -r requirements.txt
python app.py
```

The web application runs at `http://localhost:8501`.

## GitHub Actions and deployment

The repository includes `.github/workflows/ci-deploy.yml` to:

- install LibreOffice and Ghostscript in the Linux runner;
- run Python syntax checks;
- build the Docker image;
- smoke-test the container and `/api/health`;
- publish `ghcr.io/<owner>/<repository>/docutrust:latest` to GitHub Container Registry.

LibreOffice is installed using the runner's `apt-get` package manager. Ghostscript
can be installed the same way; this avoids depending on third-party Marketplace
actions for core document processing.

GitHub Pages is not suitable for this application because conversion, compression,
and cryptographic signing require a Python backend and local executables. Deploy
the published GHCR container to a container hosting service such as Render,
Fly.io, Azure Container Apps, or a VPS.

Example Docker deployment:

```bash
docker build -t docutrust .
docker run -p 8501:8501 docutrust
```.

## Features

- Office/PDF conversion through LibreOffice.
- PDF compression through Ghostscript.
- PDF page preview and a visible signature placement UI.
- Multiple PAdES signature fields in a single PDF.
- Text overlays with inline editing and drag positioning.
- Separate PDF verification and integrity-checking page.
- A generated ephemeral RSA key and self-signed certificate for each signing
  operation.
- PDF integrity verification to detect document modifications after signing.

## Important limits

File conversion cannot guarantee pixel-perfect or metadata-identical output.
LibreOffice is a format-converting office suite, not a lossless container
converter. PDF to Word/PPT may lose layout, especially for scanned or complex
PDFs. Check every converted document before distribution.

An appearance/signature image alone is not a digital signature. PAdES signatures
in this application bind the generated public key to the document cryptographic
hash. Any later content modification is reported as invalid by the verification
endpoint and should be reported as altered in PDF viewers.

Ephemeral certificates do not establish the real-world identity of a signer.
The viewer will normally classify them as an unknown or untrusted self-signed
identity. For qualified identity assurance, replace the ephemeral signer with a
certificate issued and trusted by a recognized Certificate Authority.

The privacy model of free hosted services is not equivalent to local/offline
processing. Container and web hosting providers process uploaded files on their
servers. GitHub Pages cannot run this backend; deploy DocuTrust as a container.

## Supported UI languages

- Bahasa Indonesia (`id`)
- English (`en`)
- Bahasa Melayu (`ms`)
- Chinese Simplified (`zh`)
- Myanmar (`my`)
- Vietnamese (`vi`)
- Khmer (`km`)
- Karo (`btx`)
