(() => {
  const app = document.getElementById("organizerApp");
  if (!app) return;

  const input = document.getElementById("pdfFiles");
  const fileList = document.getElementById("organizerFiles");
  const pageGrid = document.getElementById("pageGrid");
  const pageCount = document.getElementById("pageCount");
  const emptyState = document.getElementById("organizerEmpty");
  const status = document.getElementById("organizerStatus");
  const extractButton = document.getElementById("extractSelected");
  const mergedButton = document.getElementById("downloadMerged");
  const maxBytes = 200 * 1024 * 1024;
  const sources = [];
  let pages = [];
  let isProcessing = false;

  function setStatus(message, kind = "") {
    status.className = `status${kind ? ` ${kind}` : ""}`;
    status.textContent = message;
  }

  function updateControls() {
    const selectedCount = pages.filter((page) => page.selected).length;
    pageCount.textContent = app.dataset.pageSummary
      .replace("{count}", String(pages.length))
      .replace("{selected}", String(selectedCount));
    emptyState.hidden = pages.length > 0;
    pageGrid.hidden = pages.length === 0;
    fileList.hidden = sources.length === 0;
    extractButton.disabled = isProcessing || selectedCount === 0;
    mergedButton.disabled = isProcessing || pages.length === 0;
    input.disabled = isProcessing;
  }

  function makeAction(label, icon, className, action, disabled = false) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `organizer-icon-button${className ? ` ${className}` : ""}`;
    button.setAttribute("aria-label", label);
    button.title = label;
    button.textContent = icon;
    button.disabled = disabled || isProcessing;
    button.addEventListener("click", action);
    return button;
  }

  function renderFileList() {
    fileList.replaceChildren();
    sources.forEach((source) => {
      const item = document.createElement("span");
      item.className = "organizer-file-chip";
      item.textContent = source.file.name;
      fileList.appendChild(item);
    });
  }

  function renderPages() {
    pageGrid.replaceChildren();
    pages.forEach((page, index) => {
      const card = document.createElement("article");
      card.className = `organizer-page-card${page.selected ? " selected" : ""}`;
      card.setAttribute("role", "listitem");

      const top = document.createElement("div");
      top.className = "organizer-page-top";
      const checkboxLabel = document.createElement("label");
      checkboxLabel.className = "organizer-page-select";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = page.selected;
      checkbox.setAttribute("aria-label", `${app.dataset.pagePrefix} ${index + 1}`);
      checkbox.addEventListener("change", () => {
        page.selected = checkbox.checked;
        card.classList.toggle("selected", page.selected);
        updateControls();
      });
      checkboxLabel.append(checkbox, document.createTextNode(
        `${app.dataset.pagePrefix} ${index + 1}`,
      ));
      top.appendChild(checkboxLabel);

      const preview = document.createElement("img");
      preview.className = "organizer-page-preview";
      preview.src = page.preview;
      preview.alt = `${app.dataset.pagePrefix} ${index + 1}`;
      const relativeRotation = (page.rotation - page.initialRotation + 360) % 360;
      preview.style.transform = `rotate(${relativeRotation}deg)`;
      const previewFrame = document.createElement("div");
      previewFrame.className = "organizer-preview-frame";
      previewFrame.appendChild(preview);

      const sourceName = document.createElement("p");
      sourceName.className = "organizer-source-name";
      sourceName.textContent = page.fileName;

      const actions = document.createElement("div");
      actions.className = "organizer-page-actions";
      actions.append(
        makeAction(app.dataset.moveUp, "↑", "", () => movePage(index, -1), index === 0),
        makeAction(app.dataset.moveDown, "↓", "", () => movePage(index, 1), index === pages.length - 1),
        makeAction(app.dataset.rotate, "↻", "", () => rotatePage(page)),
        makeAction(app.dataset.delete, "×", "danger", () => deletePage(index)),
      );

      card.append(top, previewFrame, sourceName, actions);
      pageGrid.appendChild(card);
    });
    updateControls();
  }

  function movePage(index, offset) {
    const target = index + offset;
    if (target < 0 || target >= pages.length) return;
    [pages[index], pages[target]] = [pages[target], pages[index]];
    renderPages();
  }

  function rotatePage(page) {
    page.rotation = (page.rotation + 90) % 360;
    renderPages();
  }

  function deletePage(index) {
    pages.splice(index, 1);
    renderPages();
  }

  async function addFiles(fileCollection) {
    const files = Array.from(fileCollection || []);
    if (files.length === 0) return;
    input.value = "";

    const existingSize = sources.reduce((total, source) => total + source.bytes.byteLength, 0);
    const incomingSize = files.reduce((total, file) => total + file.size, 0);
    const arePdfs = files.every((file) => /\.pdf$/i.test(file.name) || file.type === "application/pdf");
    if (!arePdfs || files.some((file) => file.size === 0) || existingSize + incomingSize > maxBytes) {
      setStatus(app.dataset.errorFile, "error");
      return;
    }

    isProcessing = true;
    renderPages();
    setStatus(app.dataset.processing);
    const newSources = [];
    const newPages = [];
    try {
      for (const file of files) {
        const info = await window.DocuTrustSigning.loadDocument(file);
        const bytes = window.DocuTrustSigning.getSourceBytes();
        const sourceIndex = sources.length + newSources.length;
        newSources.push({ file, bytes });
        for (let pageIndex = 0; pageIndex < info.pages; pageIndex += 1) {
          const rendered = await window.DocuTrustSigning.renderPage(pageIndex + 1, 0.34);
          const rotation = ((Number(info.rotations[pageIndex]) % 360) + 360) % 360;
          newPages.push({
            fileIndex: sourceIndex,
            pageIndex,
            fileName: file.name,
            preview: rendered.image,
            initialRotation: rotation,
            rotation,
            selected: false,
          });
        }
      }
      sources.push(...newSources);
      pages.push(...newPages);
      renderFileList();
      renderPages();
      setStatus("");
    } catch (error) {
      console.error("Could not load PDFs for page organization.", error);
      setStatus(app.dataset.errorFailed, "error");
    } finally {
      isProcessing = false;
      renderPages();
    }
  }

  function downloadPdf(bytes, filename) {
    const url = URL.createObjectURL(new Blob([bytes], { type: "application/pdf" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 30_000);
  }

  async function savePages(entries, filename, successMessage) {
    if (entries.length === 0) {
      setStatus(app.dataset.errorSelection, "error");
      return;
    }
    isProcessing = true;
    renderPages();
    setStatus(app.dataset.processing);
    try {
      const bytes = await window.DocuTrustSigning.assemblePdfPages(
        sources.map((source) => source.bytes),
        entries.map(({ fileIndex, pageIndex, rotation }) => ({ fileIndex, pageIndex, rotation })),
      );
      downloadPdf(bytes, filename);
      setStatus(successMessage, "success");
    } catch (error) {
      console.error("Could not assemble the requested PDF pages.", error);
      setStatus(app.dataset.errorFailed, "error");
    } finally {
      isProcessing = false;
      renderPages();
    }
  }

  input.addEventListener("change", () => addFiles(input.files));
  extractButton.addEventListener("click", () => {
    const selected = pages.filter((page) => page.selected);
    savePages(selected, "DocuTrust-selected-pages.pdf", app.dataset.extractDone);
  });
  mergedButton.addEventListener("click", () => {
    savePages(pages, "DocuTrust-organized.pdf", app.dataset.mergeDone);
  });

  if (!window.DocuTrustSigning) {
    input.disabled = true;
    setStatus(app.dataset.errorUnavailable, "error");
  } else {
    updateControls();
    renderPages();
  }
})();
