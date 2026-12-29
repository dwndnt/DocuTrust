# Ghostscript WASM notices

DocuTrust serves `gs-worker.js` and `gs-worker.wasm` locally for in-browser PDF compression. These files are distributed under AGPL-3.0 and are based on the Ghostscript WebAssembly integration used by:

- https://github.com/palpfiction/pdf-compressor
- https://github.com/laurentmmeyer/ghostscript-pdf-compress.wasm
- https://github.com/ochachacha/ps-wasm

The local compression wrapper is `compress-worker.js`. The corresponding AGPL-3.0 license text is in the repository root `LICENSE`.

Compression runs in a browser Web Worker. The selected PDF is not uploaded to the application server.
