import { cp, mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

const root = fileURLToPath(new URL("../", import.meta.url));
const staticPath = path.join(root, "docutrust", "static");
const pdfjsPath = path.join(root, "node_modules", "pdfjs-dist");
const pdfjsOutput = path.join(staticPath, "pdfjs");

await mkdir(pdfjsOutput, { recursive: true });
await build({
  entryPoints: [path.join(staticPath, "signing-client.js")],
  bundle: true,
  minify: true,
  platform: "browser",
  format: "iife",
  target: ["es2022"],
  legalComments: "linked",
  outfile: path.join(staticPath, "sign-client.bundle.js"),
});
await cp(
  path.join(pdfjsPath, "build", "pdf.worker.min.mjs"),
  path.join(pdfjsOutput, "pdf.worker.min.mjs"),
);
await cp(path.join(pdfjsPath, "LICENSE"), path.join(pdfjsOutput, "LICENSE"));
for (const assetDirectory of ["cmaps", "standard_fonts", "wasm"]) {
  await cp(
    path.join(pdfjsPath, assetDirectory),
    path.join(pdfjsOutput, assetDirectory),
    { recursive: true },
  );
}
