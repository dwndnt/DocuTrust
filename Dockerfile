FROM node:24-slim AS signing-assets

WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY scripts/build-signing.mjs ./scripts/
COPY docutrust/static/signing-client.js ./docutrust/static/
RUN npm run build:signing

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice \
    poppler-utils \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --upgrade pip && python -m pip install -r requirements.txt

COPY . .
COPY --from=signing-assets /build/docutrust/static/sign-client.bundle.js ./docutrust/static/
COPY --from=signing-assets /build/docutrust/static/sign-client.bundle.js.LEGAL.txt ./docutrust/static/
COPY --from=signing-assets /build/docutrust/static/pdfjs ./docutrust/static/pdfjs

EXPOSE 8501
CMD ["gunicorn", "--bind", "0.0.0.0:8501", "--workers", "2", "--timeout", "180", "app:app"]
