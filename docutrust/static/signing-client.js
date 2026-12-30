import "reflect-metadata";
import { CryptoKeySigner, PDF, rgb } from "@libpdf/core";
import * as pdfjsLib from "pdfjs-dist";
import { X509CertificateGenerator } from "@peculiar/x509";

const staticRoot = typeof window !== "undefined" ? window.DOCUTRUST_STATIC_ROOT : null;
const pdfjsAssets = `${staticRoot || "/static/"}pdfjs/`;
pdfjsLib.GlobalWorkerOptions.workerSrc = `${pdfjsAssets}pdf.worker.min.mjs`;

let sourceBytes = null;
let previewDocument = null;

function getPdfJsOptions(data) {
  return {
    data,
    cMapUrl: `${pdfjsAssets}cmaps/`,
    cMapPacked: true,
    standardFontDataUrl: `${pdfjsAssets}standard_fonts/`,
    wasmUrl: `${pdfjsAssets}wasm/`,
    enableXfa: false,
  };
}

async function loadDocument(file) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  const loadingTask = pdfjsLib.getDocument(getPdfJsOptions(bytes.slice()));
  const nextPreviewDocument = await loadingTask.promise;
  sourceBytes = bytes;
  previewDocument = nextPreviewDocument;

  const widths = [];
  const heights = [];
  const rotations = [];
  for (let pageNumber = 1; pageNumber <= previewDocument.numPages; pageNumber += 1) {
    const page = await previewDocument.getPage(pageNumber);
    const viewport = page.getViewport({ scale: 1 });
    widths.push(viewport.width);
    heights.push(viewport.height);
    rotations.push(page.rotate);
  }

  return { pages: previewDocument.numPages, widths, heights, rotations };
}

function getSourceBytes() {
  if (!sourceBytes) {
    throw new Error("Unggah PDF terlebih dahulu.");
  }
  return sourceBytes.slice();
}

async function renderPage(pageNumber, scale) {
  if (!previewDocument) {
    throw new Error("PDF belum dimuat di browser.");
  }

  const page = await previewDocument.getPage(Number(pageNumber));
  const viewport = page.getViewport({ scale: Number(scale) });
  const canvas = document.createElement("canvas");
  canvas.width = Math.ceil(viewport.width);
  canvas.height = Math.ceil(viewport.height);
  const context = canvas.getContext("2d", { alpha: false });
  if (!context) {
    throw new Error("Browser tidak dapat membuat pratinjau PDF.");
  }

  await page.render({ canvas, canvasContext: context, viewport }).promise;
  return {
    image: canvas.toDataURL("image/jpeg", 0.92),
    width: viewport.width,
    height: viewport.height,
  };
}

function assertPercentage(value, label) {
  const number = Number(value);
  if (!Number.isFinite(number) || number < 0 || number > 100) {
    throw new Error(`${label} tidak valid.`);
  }
  return number;
}

function getPage(pdf, pageNumber) {
  const page = pdf.getPage(Number(pageNumber) - 1);
  if (!page) {
    throw new Error(`Halaman ${pageNumber} tidak tersedia.`);
  }
  return page;
}

async function trimSignature(blob) {
  const bitmap = await createImageBitmap(blob);
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  if (!context) {
    bitmap.close();
    throw new Error("Tanda tangan tidak dapat dibaca oleh browser.");
  }

  context.drawImage(bitmap, 0, 0);
  bitmap.close();
  const image = context.getImageData(0, 0, canvas.width, canvas.height);
  let left = canvas.width;
  let top = canvas.height;
  let right = -1;
  let bottom = -1;

  for (let y = 0; y < canvas.height; y += 1) {
    for (let x = 0; x < canvas.width; x += 1) {
      if (image.data[(y * canvas.width + x) * 4 + 3] > 8) {
        left = Math.min(left, x);
        top = Math.min(top, y);
        right = Math.max(right, x);
        bottom = Math.max(bottom, y);
      }
    }
  }

  if (right < left || bottom < top) {
    throw new Error("Gambar tanda tangan kosong atau tidak berisi goresan.");
  }

  const cropped = document.createElement("canvas");
  cropped.width = right - left + 1;
  cropped.height = bottom - top + 1;
  const croppedContext = cropped.getContext("2d");
  if (!croppedContext) {
    throw new Error("Tanda tangan tidak dapat diproses oleh browser.");
  }
  croppedContext.drawImage(
    canvas,
    left,
    top,
    cropped.width,
    cropped.height,
    0,
    0,
    cropped.width,
    cropped.height,
  );

  const png = await new Promise((resolve, reject) => {
    cropped.toBlob((result) => {
      if (result) {
        resolve(result);
      } else {
        reject(new Error("Tanda tangan tidak dapat dikonversi ke PNG."));
      }
    }, "image/png");
  });
  return new Uint8Array(await png.arrayBuffer());
}

function escapeDistinguishedName(value) {
  return value
    .replace(/[\u0000-\u001f\u007f]/g, "")
    .replace(/([,+"\\<>;=])/g, "\\$1")
    .replace(/^ /, "\\ ")
    .replace(/ $/, "\\ ");
}

export async function createEphemeralSigner(name) {
  const algorithm = {
    name: "RSASSA-PKCS1-v1_5",
    modulusLength: 2048,
    publicExponent: new Uint8Array([1, 0, 1]),
    hash: "SHA-256",
  };
  const keyPair = await crypto.subtle.generateKey(algorithm, false, ["sign", "verify"]);
  const commonName = String(name || "").trim().slice(0, 128) || "DocuTrust Ephemeral Signer";
  const certificate = await X509CertificateGenerator.createSelfSigned({
    name: `CN=${escapeDistinguishedName(commonName)},O=DocuTrust`,
    keys: keyPair,
    signingAlgorithm: { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    notBefore: new Date(Date.now() - 5 * 60 * 1000),
    notAfter: new Date(Date.now() + 365 * 24 * 60 * 60 * 1000),
  });

  return new CryptoKeySigner(
    keyPair.privateKey,
    new Uint8Array(certificate.rawData),
    "RSA",
    "RSASSA-PKCS1-v1_5",
  );
}

function drawTextField(pdf, textField) {
  const page = getPage(pdf, textField.page);
  const x = (page.width * assertPercentage(textField.x, "Posisi teks")) / 100;
  const top = (page.height * assertPercentage(textField.y, "Posisi teks")) / 100;
  const size = Number(textField.size);
  const text = String(textField.text || "").trim();
  const colorHex = String(textField.color || "#172033");
  if (!Number.isFinite(size) || size < 4 || size > 96 || !text) {
    throw new Error("Ukuran atau isi teks tidak valid.");
  }
  if (!/^#[0-9a-f]{6}$/i.test(colorHex)) {
    throw new Error("Warna teks tidak valid.");
  }

  const color = rgb(
    Number.parseInt(colorHex.slice(1, 3), 16) / 255,
    Number.parseInt(colorHex.slice(3, 5), 16) / 255,
    Number.parseInt(colorHex.slice(5, 7), 16) / 255,
  );
  page.drawText(text, {
    x,
    y: page.height - top - size,
    size,
    color,
    maxWidth: Math.max(1, page.width - x - 18),
    lineHeight: size * 1.2,
  });
}

export async function signPdfBytes(pdfBytes, { signatureBytes, placements, textFields, signerName }) {
  if (!signatureBytes && placements.length === 0 && textFields.length === 0) {
    throw new Error("Tambahkan tanda tangan atau teks terlebih dahulu.");
  }
  if (signatureBytes && placements.length === 0) {
    throw new Error("Tambahkan minimal satu posisi untuk tanda tangan.");
  }
  if (!signatureBytes && placements.length > 0) {
    throw new Error("Gambar tanda tangan diperlukan untuk posisi tanda tangan.");
  }

  const pdf = await PDF.load(pdfBytes.slice());
  const signedFields = pdf.getForm()?.getSignatureFields().filter((field) => field.isSigned()) ?? [];
  if (signedFields.length > 0) {
    throw new Error("PDF sudah memiliki tanda tangan digital. Perubahan dapat membatalkan tanda tangan yang ada.");
  }

  const incrementalBlocker = pdf.canSaveIncrementally();
  if (incrementalBlocker) {
    throw new Error(`PDF ini tidak dapat disimpan secara inkremental (${incrementalBlocker}). Gunakan jalur server sebagai alternatif.`);
  }

  const image = signatureBytes ? pdf.embedPng(signatureBytes) : null;

  for (const textField of textFields) {
    drawTextField(pdf, textField);
  }

  for (const placement of placements) {
    const page = getPage(pdf, placement.page);
    const x = (page.width * assertPercentage(placement.x, "Posisi tanda tangan")) / 100;
    const top = (page.height * assertPercentage(placement.y, "Posisi tanda tangan")) / 100;
    const width = (page.width * assertPercentage(placement.width, "Lebar tanda tangan")) / 100;
    const height = (page.height * assertPercentage(placement.height, "Tinggi tanda tangan")) / 100;
    if (width <= 0 || height <= 0) {
      throw new Error("Ukuran tanda tangan harus lebih besar dari nol.");
    }

    if (image) {
      const scale = Math.min(width / image.width, height / image.height);
      const drawWidth = image.width * scale;
      const drawHeight = image.height * scale;
      page.drawImage(image, {
        x: x + (width - drawWidth) / 2,
        y: page.height - top - height + (height - drawHeight) / 2,
        width: drawWidth,
        height: drawHeight,
      });
    }
  }

  let currentBytes = await pdf.save({ incremental: true });
  const signer = await createEphemeralSigner(signerName);
  const signatureCount = Math.max(placements.length, textFields.length > 0 ? 1 : 0);
  const warnings = [];

  for (let index = 0; index < signatureCount; index += 1) {
    const signingPdf = await PDF.load(currentBytes);
    const result = await signingPdf.sign({
      signer,
      level: "B-B",
      subFilter: "ETSI.CAdES.detached",
      reason: "Signed through DocuTrust",
      fieldName: `DocuTrustPAdES_${index + 1}`,
    });
    currentBytes = result.bytes;
    warnings.push(...result.warnings.map((warning) => String(warning)));
  }

  return { bytes: currentBytes, warnings };
}

async function signDocument({ signatureBlob, placements, textFields, signerName }) {
  if (!sourceBytes) {
    throw new Error("Unggah PDF terlebih dahulu.");
  }
  const signatureBytes = signatureBlob ? await trimSignature(signatureBlob) : null;
  return signPdfBytes(sourceBytes, { signatureBytes, placements, textFields, signerName });
}

export async function assemblePdfPages(sourceBytesList, pageEntries) {
  if (!Array.isArray(sourceBytesList) || sourceBytesList.length === 0) {
    throw new Error("Tambahkan setidaknya satu PDF.");
  }
  if (!Array.isArray(pageEntries) || pageEntries.length === 0) {
    throw new Error("PDF hasil harus memiliki setidaknya satu halaman.");
  }

  const output = PDF.create();
  const documents = new Map();

  for (const entry of pageEntries) {
    if (
      !Number.isInteger(entry.fileIndex) ||
      entry.fileIndex < 0 ||
      entry.fileIndex >= sourceBytesList.length
    ) {
      throw new RangeError("Referensi file PDF tidak valid.");
    }
    let source = documents.get(entry.fileIndex);
    if (!source) {
      source = await PDF.load(sourceBytesList[entry.fileIndex].slice());
      documents.set(entry.fileIndex, source);
    }
    if (
      !Number.isInteger(entry.pageIndex) ||
      entry.pageIndex < 0 ||
      entry.pageIndex >= source.getPages().length
    ) {
      throw new RangeError("Referensi halaman PDF tidak valid.");
    }
    if (![0, 90, 180, 270].includes(entry.rotation)) {
      throw new RangeError("Rotasi halaman PDF tidak valid.");
    }

    const [page] = await output.copyPagesFrom(source, [entry.pageIndex]);
    page.setRotation(entry.rotation);
  }

  return output.save();
}

if (typeof window !== "undefined") {
  window.DocuTrustSigning = {
    loadDocument,
    renderPage,
    getSourceBytes,
    signDocument,
    assemblePdfPages,
  };
}
