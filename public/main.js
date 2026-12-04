// Sends call, text and form clicks to Google Analytics / Google Ads (if their tags are installed).
// Event names: call_click, text_click, form_submit.
(function () {
  window.dataLayer = window.dataLayer || [];
  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-track]");
    if (!el || el.type === "submit") return;
    send(el.getAttribute("data-track"));
  });
  document.addEventListener("submit", function (e) {
    var form = e.target.closest("form.book");
    if (form) send("form_submit", { placement: (form.elements.placement || {}).value });
  });
  function send(name, params) {
    params = params || {};
    window.dataLayer.push(Object.assign({ event: name }, params));
    if (typeof window.gtag === "function") window.gtag("event", name, params);
  }
})();
