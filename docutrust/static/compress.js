(() => {
  const app = document.getElementById("compressionApp");
  if (!app) return;

  const input = document.getElementById("file");
  const dropzone = document.getElementById("dropzone");
  const fileSummary = document.getElementById("fileSummary");
  const fileName = document.getElementById("fileName");
  const fileSize = document.getElementById("fileSize");
  const quality = document.getElementById("quality");
  const compressButton = document.getElementById("compress");
  const removeButton = document.getElementById("removeFile");
  const progress = document.getElementById("progress");
  const progressText = document.getElementById("progressText");
  const result = document.getElementById("result");
  const resultText = document.getElementById("resultText");
  const download = document.getElementById("download");
  const status = document.getElementById("status");
  const scriptUrl = document.currentScript.src;
  const maxFileSize = 200 * 1024 * 1024;
  let selectedFile = null;
  let outputUrl = null;
  let isProcessing = false;

  function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    const units = ["KB", "MB", "GB"];
    let value = bytes / 1024;
    let unit = units[0];
    for (let index = 0; value >= 1024 && index < units.length - 1; index += 1) {
      value /= 1024;
      unit = units[index + 1];
    }
    return `${value.toFixed(value >= 10 ? 1 : 2)} ${unit}`;
  }

  function clearOutput() {
    if (outputUrl) URL.revokeObjectURL(outputUrl);
    outputUrl = null;
    download.removeAttribute("href");
    result.hidden = true;
  }

  function setStatus(message, kind = "") {
    status.className = `status${kind ? ` ${kind}` : ""}`;
    status.textContent = message;
  }

  function selectFile(file) {
    if (!file) return;
    const isPdf = file.type === "application/pdf" || /\.pdf$/i.test(file.name);
    if (!isPdf || file.size === 0 || file.size > maxFileSize) {
      resetFile();
      setStatus(app.dataset.fileError, "error");
      return;
    }
    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatSize(file.size);
    dropzone.hidden = true;
    fileSummary.hidden = false;
    compressButton.disabled = isProcessing;
    clearOutput();
    setStatus("");
  }

  function resetFile() {
    selectedFile = null;
    input.value = "";
    dropzone.hidden = false;
    fileSummary.hidden = true;
    compressButton.disabled = true;
    clearOutput();
    setStatus("");
  }

  function compressInWorker(file, preset) {
    return file.arrayBuffer().then((fileBytes) => new Promise((resolve, reject) => {
      const worker = new Worker(new URL("ghostscript/compress-worker.js", scriptUrl));
      const requestId = `${Date.now()}-${Math.random()}`;
      const timeoutId = window.setTimeout(() => {
        worker.terminate();
        reject(new Error("Compression timed out. Try a smaller PDF or a device with more memory."));
      }, 10 * 60 * 1000);

      function finish(error, outputBytes) {
        window.clearTimeout(timeoutId);
        worker.terminate();
        if (error) reject(error);
        else resolve(new Blob([outputBytes], { type: "application/pdf" }));
      }

      worker.onmessage = (event) => {
        const message = event.data || {};
        if (message.id !== requestId) return;
        if (!message.ok) {
          finish(new Error(message.error || "Ghostscript could not compress this PDF."));
          return;
        }
        finish(null, message.outputBytes);
      };
      worker.onerror = (event) => {
        event.preventDefault();
        finish(new Error(event.message || "The local compression worker failed to start."));
      };
      worker.postMessage({ id: requestId, fileBytes, preset }, [fileBytes]);
    }));
  }

  input.addEventListener("change", () => selectFile(input.files && input.files[0]));
  removeButton.addEventListener("click", resetFile);

  for (const eventName of ["dragenter", "dragover"]) {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("drag-over");
    });
  }
  for (const eventName of ["dragleave", "drop"]) {
    dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove("drag-over");
    });
  }
  dropzone.addEventListener("drop", (event) => selectFile(event.dataTransfer.files[0]));
  window.addEventListener("beforeunload", clearOutput);

  compressButton.addEventListener("click", async () => {
    if (!selectedFile || isProcessing) return;
    isProcessing = true;
    compressButton.disabled = true;
    progress.hidden = false;
    progressText.textContent = app.dataset.running;
    clearOutput();
    setStatus("");

    try {
      const compressedBlob = await compressInWorker(selectedFile, quality.value);
      const compressedSize = compressedBlob.size;
      const percentSmaller = Math.max(0, (1 - compressedSize / selectedFile.size) * 100).toFixed(1);
      const template = compressedSize < selectedFile.size
        ? app.dataset.resultSmaller
        : app.dataset.resultLarger;
      resultText.textContent = template
        .replace("{before}", formatSize(selectedFile.size))
        .replace("{after}", formatSize(compressedSize))
        .replace("{percent}", percentSmaller);
      outputUrl = URL.createObjectURL(compressedBlob);
      download.href = outputUrl;
      download.download = selectedFile.name.replace(/\.pdf$/i, "") + "-compressed.pdf";
      result.hidden = false;
      if (window.DocuTrustAnalytics) window.DocuTrustAnalytics.track("pdf_compress_success");
    } catch (error) {
      setStatus(`${app.dataset.errorPrefix}${error.message}`, "error");
      if (window.DocuTrustAnalytics) window.DocuTrustAnalytics.track("pdf_compress_error");
    } finally {
      progress.hidden = true;
      isProcessing = false;
      compressButton.disabled = !selectedFile;
    }
  });
})();
