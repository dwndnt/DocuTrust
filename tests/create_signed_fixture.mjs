import { writeFile } from "node:fs/promises";
import { PDF } from "@libpdf/core";
import { signPdfBytes } from "../docutrust/static/signing-client.js";

const outputPath = process.argv[2];
if (!outputPath) {
  throw new Error("Provide an output PDF path.");
}

const source = PDF.create();
source.addPage({ size: "a4" });
const signatureBytes = Uint8Array.from(
  Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNgAAAAAgABSK+kcQAAAABJRU5ErkJggg==",
    "base64",
  ),
);
const signed = await signPdfBytes(await source.save(), {
  signatureBytes,
  placements: [
    { page: 1, x: 10, y: 20, width: 20, height: 8 },
    { page: 1, x: 50, y: 20, width: 20, height: 8 },
  ],
  textFields: [],
  signerName: "DocuTrust Integrity Test",
});

await writeFile(outputPath, signed.bytes);
