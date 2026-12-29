import assert from "node:assert/strict";
import test from "node:test";
import { PDF } from "@libpdf/core";
import { signPdfBytes } from "../docutrust/static/signing-client.js";

test("adds client-generated PAdES signatures incrementally", async () => {
  const source = PDF.create();
  const page = source.addPage({ size: "a4" });
  page.drawText("Original page content", { x: 48, y: 780, size: 12 });
  const sourceBytes = await source.save();

  const signed = await signPdfBytes(sourceBytes, {
    signatureBytes: null,
    placements: [],
    textFields: [
      { page: 1, x: 10, y: 20, text: "Approved", size: 12, color: "#172033" },
    ],
    signerName: "DocuTrust Test",
  });
  const output = await PDF.load(signed.bytes);
  const signatures = output.getForm()?.getSignatureFields().filter((field) => field.isSigned()) ?? [];

  assert.equal(signatures.length, 1);
  assert.ok(signed.bytes.length > sourceBytes.length);
  assert.deepEqual(signed.bytes.slice(0, sourceBytes.length), sourceBytes);
});

test("creates one PAdES signature for each visual signature placement", async () => {
  const source = PDF.create();
  source.addPage({ size: "a4" });
  const sourceBytes = await source.save();
  const signatureBytes = Uint8Array.from(
    Buffer.from(
      "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNgAAAAAgABSK+kcQAAAABJRU5ErkJggg==",
      "base64",
    ),
  );
  const signed = await signPdfBytes(sourceBytes, {
    signatureBytes,
    placements: [
      { page: 1, x: 10, y: 20, width: 20, height: 8 },
      { page: 1, x: 50, y: 20, width: 20, height: 8 },
    ],
    textFields: [],
    signerName: "DocuTrust Multi-signature Test",
  });
  const output = await PDF.load(signed.bytes);
  const signatures = output.getForm()?.getSignatureFields().filter((field) => field.isSigned()) ?? [];

  assert.equal(signatures.length, 2);
  assert.deepEqual(signed.bytes.slice(0, sourceBytes.length), sourceBytes);
});
