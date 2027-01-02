(async function () {
  const eventLabels = {
    page_view: "Pengunjung membuka DocuTrust",
    pdf_sign_open: "Membuka fitur tanda tangan",
    pdf_sign_success: "Berhasil menandatangani PDF",
    pdf_compress_open: "Membuka fitur kompresi",
    pdf_compress_success: "Berhasil mengompres PDF",
    pdf_compress_error: "Terjadi kegagalan kompresi",
  };
  const daysSelect = document.getElementById("analyticsDays");
  const rows = document.getElementById("analyticsRows");

  async function loadStats() {
    const response = await fetch(`/api/analytics/stats?days=${encodeURIComponent(daysSelect.value)}`);
    if (response.status === 401) {
      window.location.href = "/analytics";
      return;
    }
    const data = await response.json();
    document.getElementById("metricVisitors").textContent = data.unique_visitors;
    document.getElementById("metricPageView").textContent = data.counts.page_view;
    document.getElementById("metricSignSuccess").textContent = data.counts.pdf_sign_success;
    document.getElementById("metricCompressSuccess").textContent = data.counts.pdf_compress_success;
    document.getElementById("metricCompressError").textContent = data.counts.pdf_compress_error;
    rows.innerHTML = "";
    Object.keys(eventLabels).forEach((event) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${eventLabels[event]}</td><td>${data.counts[event] || 0}</td>`;
      rows.appendChild(tr);
    });
  }

  daysSelect.addEventListener("change", loadStats);
  loadStats();
})();
