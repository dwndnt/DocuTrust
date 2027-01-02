(function () {
  const endpoint = window.DOCUTRUST_GOATCOUNTER_URL;
  const pendingEvents = [];
  const allowed = new Set([
    "page_view",
    "pdf_sign_open",
    "pdf_sign_success",
    "pdf_compress_open",
    "pdf_compress_success",
    "pdf_compress_error",
  ]);

  function countEvent(event) {
    if (!allowed.has(event) || !endpoint) return;
    if (window.goatcounter && typeof window.goatcounter.count === "function") {
      window.goatcounter.count({ path: event, title: event });
      return;
    }
    pendingEvents.push(event);
  }

  window.DocuTrustAnalytics = { track: countEvent };

  if (endpoint) {
    window.goatcounter = window.goatcounter || {};
    window.goatcounter.no_onload = true;
    const script = document.createElement("script");
    script.async = true;
    script.dataset.goatcounter = endpoint;
    script.src = "//gc.zgo.at/count.js";
    script.onload = () => {
      while (pendingEvents.length) countEvent(pendingEvents.shift());
    };
    document.head.appendChild(script);
  }

  const pageEvent = document.body && document.body.dataset.analyticsPage;
  if (pageEvent) countEvent(pageEvent);
})();
