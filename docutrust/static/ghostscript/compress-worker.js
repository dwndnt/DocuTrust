self.addEventListener("message", (event) => {
  const { id, fileBytes, preset } = event.data || {};
  const supportedPresets = ["/screen", "/ebook", "/printer", "/prepress"];
  if (!id || !(fileBytes instanceof ArrayBuffer) || !supportedPresets.includes(preset)) {
    self.postMessage({ id, ok: false, error: "Invalid compression request." });
    return;
  }

  let replied = false;
  const fail = (error) => {
    if (replied) return;
    replied = true;
    self.postMessage({ id, ok: false, error: String(error || "Ghostscript failed.") });
  };

  self.Module = {
    arguments: [
      "-sDEVICE=pdfwrite",
      "-dCompatibilityLevel=1.4",
      `-dPDFSETTINGS=${preset}`,
      "-dNOPAUSE",
      "-dQUIET",
      "-dBATCH",
      "-sOutputFile=output.pdf",
      "input.pdf",
    ],
    locateFile: (path) => new URL(path, self.location.href).href,
    preRun: [() => {
      self.Module.FS.writeFile("input.pdf", new Uint8Array(fileBytes));
    }],
    postRun: [() => {
      if (replied) return;
      try {
        const result = self.Module.FS.readFile("output.pdf");
        if (!result.length) throw new Error("Ghostscript produced an empty PDF.");
        const outputBytes = result.buffer.slice(result.byteOffset, result.byteOffset + result.byteLength);
        replied = true;
        self.postMessage({ id, ok: true, outputBytes }, [outputBytes]);
      } catch (error) {
        fail(error.message);
      }
    }],
    onAbort: (reason) => fail(reason),
    print: () => {},
    printErr: () => {},
  };

  try {
    importScripts("./gs-worker.js");
  } catch (error) {
    fail(error.message);
  }
});
