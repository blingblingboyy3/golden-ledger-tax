// Golden Ledger Tax: ad attribution and conversion tracking.
// Tag IDs come from site.config.json -> "tracking" (the build writes them to window.GL_TRACK).
//
//   call_click   tap on any call button   -> GA4 event, Google Ads call conversion, Meta "Contact"
//   text_click   tap on "Text us"         -> GA4 event
//   form_submit  booking form sent        -> GA4 event
//   thank-you page after a real submit    -> Google Ads form conversion, Meta "Lead", GA4 "generate_lead"
(function () {
  var T = window.GL_TRACK || {};
  var ATTR_KEY = "gl_attr";
  var SENT_KEY = "gl_form_sent";
  var ATTR_DAYS = 90;
  var CLICK_PARAMS = ["utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "gclid", "fbclid"];

  window.dataLayer = window.dataLayer || [];

  function store(kind) {
    try { return window[kind]; } catch (e) { return null; }
  }
  function get(kind, key) {
    var s = store(kind);
    try { return s ? s.getItem(key) : null; } catch (e) { return null; }
  }
  function set(kind, key, value) {
    var s = store(kind);
    try { if (s) value === null ? s.removeItem(key) : s.setItem(key, value); } catch (e) {}
  }

  // 1. Remember where this visitor came from. A new ad click replaces the old source;
  //    otherwise the first visit's source is kept for 90 days.
  function readAttribution() {
    var saved = null;
    try { saved = JSON.parse(get("localStorage", ATTR_KEY) || "null"); } catch (e) {}
    if (saved && Date.now() - (saved.t || 0) > ATTR_DAYS * 864e5) saved = null;

    var q = new URLSearchParams(window.location.search);
    var fromUrl = {};
    var hasClick = false;
    CLICK_PARAMS.forEach(function (k) {
      var v = q.get(k);
      if (v) { fromUrl[k] = v.slice(0, 200); hasClick = true; }
    });

    if (hasClick || !saved) {
      var ref = document.referrer && document.referrer.indexOf(window.location.host) === -1 ? document.referrer : "";
      saved = Object.assign({ t: Date.now(), landing_page: window.location.pathname, referrer: ref.slice(0, 200) }, fromUrl);
      set("localStorage", ATTR_KEY, JSON.stringify(saved));
    }
    return saved;
  }
  var attribution = readAttribution();

  // 2. Fill the hidden fields so each booking shows which ad or site it came from.
  function fillHidden(form) {
    var fields = form.querySelectorAll("[data-attr]");
    for (var i = 0; i < fields.length; i++) {
      var k = fields[i].getAttribute("data-attr");
      fields[i].value = attribution[k] || "";
    }
  }
  document.querySelectorAll("form.book").forEach(fillHidden);

  // 3. Send events.
  function gtagSafe() {
    if (typeof window.gtag === "function") window.gtag.apply(null, arguments);
  }
  function fbqSafe() {
    if (typeof window.fbq === "function") window.fbq.apply(null, arguments);
  }
  function send(name, params) {
    params = params || {};
    window.dataLayer.push(Object.assign({ event: name }, params));
    gtagSafe("event", name, params);
  }

  document.addEventListener("click", function (e) {
    var el = e.target.closest("[data-track]");
    if (!el || el.type === "submit") return;
    var name = el.getAttribute("data-track");
    send(name);
    if (name === "call_click") {
      if (T.call) gtagSafe("event", "conversion", { send_to: T.call });
      if (T.meta) fbqSafe("track", "Contact");
    }
  });

  document.addEventListener("submit", function (e) {
    var form = e.target.closest("form.book");
    if (!form) return;
    fillHidden(form);
    send("form_submit", { placement: (form.elements.placement || {}).value });
    set("sessionStorage", SENT_KEY, String(Date.now()));
    // Preview builds (GitHub Pages) can't receive forms: show the thank-you page, send nothing.
    if (document.body.hasAttribute("data-preview")) {
      e.preventDefault();
      window.location.href = form.getAttribute("action");
    }
  });

  // 4. Thank-you page: count the lead once, and only after a real form submit
  //    (not on reloads or if someone opens /thanks/ directly).
  if (document.body.getAttribute("data-page") === "thanks") {
    var sent = Number(get("sessionStorage", SENT_KEY) || 0);
    if (sent && Date.now() - sent < 30 * 60 * 1000) {
      set("sessionStorage", SENT_KEY, null);
      var id = "lead-" + sent;
      send("generate_lead", { transaction_id: id });
      if (T.form) gtagSafe("event", "conversion", { send_to: T.form, transaction_id: id });
      if (T.meta) fbqSafe("track", "Lead", {}, { eventID: id });
    }
  }
})();
