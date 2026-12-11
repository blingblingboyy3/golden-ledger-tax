#!/usr/bin/env python3
"""Build the static site into dist/.

Reads site.config.json (business details) and content/<lang>.json (page wording),
and writes plain HTML. Standard library only; works on Python 3.8+.

    python3 build.py
"""
import datetime
import hashlib
import html
import json
import os
import re
import shutil
from pathlib import Path
from urllib.parse import quote_plus

ROOT = Path(__file__).parent
DIST = ROOT / "dist"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


CFG = load(ROOT / "site.config.json")
B = CFG["business"]
SITE = CFG["site"]
DEFAULT_LANG = SITE.get("defaultLanguage", "en")

# For previews hosted in a sub-folder (GitHub Pages): BASE_PATH=/golden-ledger-tax PREVIEW=1 python3 build.py
BASE = os.environ.get("BASE_PATH", "").rstrip("/")
PREVIEW = os.environ.get("PREVIEW") == "1"
TRK = CFG.get("tracking", {})
_ID_RULES = {
    "ga4MeasurementId": r"G-[A-Z0-9]+",
    "googleAdsId": r"AW-[0-9]+",
    "googleAdsFormLabel": r"[A-Za-z0-9_-]+",
    "googleAdsCallLabel": r"[A-Za-z0-9_-]+",
    "metaPixelId": r"[0-9]+",
}
for _k, _rule in _ID_RULES.items():
    _v = TRK.get(_k, "")
    if _v and not re.fullmatch(_rule, _v):
        raise SystemExit("site.config.json tracking.{} looks wrong: {!r}".format(_k, _v))
PREVIEW_ATTR = ' data-preview="1"' if PREVIEW else ""


def asset(name):
    """Link to a file in public/ with a version tag, so browsers fetch it again when it changes."""
    tag = hashlib.sha256((ROOT / "public" / name).read_bytes()).hexdigest()[:8]
    return "{}/{}?v={}".format(BASE, name, tag)


def href(path):
    """Link inside the site (adds BASE_PATH when set)."""
    return BASE + path


def esc(s):
    return html.escape(str(s), quote=True)


def digits(phone):
    d = re.sub(r"\D", "", phone)
    return "+1" + d if len(d) == 10 else "+" + d


def loc(value, lang):
    """Pick the right language from {"en": ..., "es": ...}, falling back to the default."""
    if isinstance(value, dict):
        return value.get(lang) or value.get(DEFAULT_LANG) or ""
    return value or ""


def fill(text):
    """Replace {name}, {phone}, ... with config values."""
    values = {
        "name": B["name"],
        "preparer": B["preparerName"],
        "phone": B["phone"],
        "city": B["publicCity"],
        "state": B["publicState"],
    }
    return re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), m.group(0)), text)


def t(text):
    return esc(fill(text))


def local_name(c, word):
    """Translate a config word such as "Spanish" using the "names" list in content/<lang>.json."""
    return c.get("names", {}).get(word, word)


def month_year(c):
    today = datetime.date.today()
    if c.get("months"):
        return "{} de {}".format(c["months"][today.month - 1], today.year)
    return today.strftime("%B %Y")


def lang_path(code):
    return "/" if code == DEFAULT_LANG else "/{}/".format(code)


def read_partial(name):
    p = ROOT / "tracking" / name
    return p.read_text(encoding="utf-8") if p.exists() else ""


# ---------- pieces ----------

TEL = "tel:" + digits(B["phone"])
SMS = "sms:" + digits(B["phone"])
SHOW_ADDR = B.get("showStreetAddress") and B["address"].get("street")


def map_query():
    a = B["address"]
    if SHOW_ADDR:
        return "{}, {}, {} {}".format(a["street"], a["city"], a["state"], a["zip"])
    return "{}, {}".format(B["publicCity"], B["publicState"])


def booking_form(c, placement):
    f = c["form"]
    title = f["title"] if placement == "top" else f["titleBottom"]
    uid = placement
    ret = "".join("<option>{}</option>".format(esc(o)) for o in f["returnOptions"])
    times = "".join("<option>{}</option>".format(esc(o)) for o in f["timeOptions"])
    action = href(lang_path(c["code"]) + "thanks/")
    return """
<form class="book" name="booking" method="POST" action="{action}" data-netlify="true" netlify-honeypot="company" id="book-{uid}">
  <input type="hidden" name="form-name" value="booking">
  <input type="hidden" name="placement" value="{uid}">
  <input type="hidden" name="language" value="{lang}">
  <input type="hidden" name="utm_source" data-attr="utm_source">
  <input type="hidden" name="utm_medium" data-attr="utm_medium">
  <input type="hidden" name="utm_campaign" data-attr="utm_campaign">
  <input type="hidden" name="utm_term" data-attr="utm_term">
  <input type="hidden" name="utm_content" data-attr="utm_content">
  <input type="hidden" name="gclid" data-attr="gclid">
  <input type="hidden" name="fbclid" data-attr="fbclid">
  <input type="hidden" name="landing_page" data-attr="landing_page">
  <input type="hidden" name="referrer" data-attr="referrer">
  <p class="hp"><label>Company <input name="company" tabindex="-1" autocomplete="off"></label></p>
  <h2 class="book__title">{title}</h2>
  <p class="book__intro">{intro}</p>
  <div class="field"><label for="n-{uid}">{l_name}</label><input id="n-{uid}" name="name" autocomplete="name" required></div>
  <div class="field-row">
    <div class="field"><label for="p-{uid}">{l_phone}</label><input id="p-{uid}" name="phone" type="tel" autocomplete="tel" inputmode="tel" required></div>
    <div class="field"><label for="e-{uid}">{l_email}</label><input id="e-{uid}" name="email" type="email" autocomplete="email" required></div>
  </div>
  <div class="field-row">
    <div class="field"><label for="r-{uid}">{l_ret}</label><select id="r-{uid}" name="return_type" required><option value="">{choose}</option>{ret}</select></div>
    <div class="field"><label for="t-{uid}">{l_time}</label><select id="t-{uid}" name="contact_time" required><option value="">{choose}</option>{times}</select></div>
  </div>
  <button class="btn btn--brass btn--block" type="submit" data-track="form_submit">{submit}</button>
  <p class="book__privacy">{privacy}</p>
</form>""".format(
        action=action, uid=uid, lang=c["code"], title=t(title), intro=t(f["intro"]),
        l_name=t(f["name"]), l_phone=t(f["phone"]), l_email=t(f["email"]),
        l_ret=t(f["returnType"]), l_time=t(f["contactTime"]), choose=t(f["choose"]),
        ret=ret, times=times, submit=t(f["submit"]), privacy=t(f["privacy"]),
    )


def lang_toggle(langs, current, label="Language"):
    """A button for each other language, named in that language (for example "Español")."""
    others = [c for c in langs if c["code"] != current]
    if not others:
        return ""
    globe = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8">'
             '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18"/></svg>')
    links = "".join('<a href="{}" hreflang="{}" lang="{}">{}{}</a>'.format(
        href(lang_path(c["code"])), c["code"], c["code"], globe, esc(c["languageName"])) for c in others)
    return '<nav class="langs" aria-label="{}">{}</nav>'.format(label, links)


def schema(c, faq_items):
    addr = {"@type": "PostalAddress", "addressLocality": B["publicCity"],
            "addressRegion": B["publicState"], "addressCountry": "US"}
    if SHOW_ADDR:
        a = B["address"]
        addr = {"@type": "PostalAddress", "streetAddress": a["street"], "addressLocality": a["city"],
                "addressRegion": a["state"], "postalCode": a["zip"], "addressCountry": "US"}
    area = [{"@type": "City", "name": "{}, {}".format(x, B["publicState"])}
            for x in B["serviceArea"] if not x.startswith("the ")]
    area.append({"@type": "Place", "name": "Lehigh Valley, PA"})
    if B.get("remoteNationwide"):
        area.append({"@type": "Country", "name": "United States"})
    biz = {
        "@context": "https://schema.org",
        "@type": "AccountingService",
        "@id": SITE["url"].rstrip("/") + "/#business",
        "name": B["name"],
        "url": SITE["url"],
        "telephone": digits(B["phone"]),
        "address": addr,
        "areaServed": area,
        "knowsLanguage": B["languagesSpoken"],
        "employee": {"@type": "Person", "name": B["preparerName"], "jobTitle": "Tax preparer"},
        "hasOfferCatalog": {
            "@type": "OfferCatalog", "name": "Tax services",
            "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": loc(s["name"], c["code"])}}
                for s in CFG["services"]
            ],
        },
    }
    if B.get("email"):
        biz["email"] = B["email"]
    faq = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": fill(i["q"]),
                        "acceptedAnswer": {"@type": "Answer", "text": fill(i["a"])}} for i in faq_items],
    }
    out = ""
    for obj in (biz, faq):
        out += '<script type="application/ld+json">{}</script>\n'.format(
            json.dumps(obj, ensure_ascii=False).replace("</", "<\\/"))
    return out


def tracking_tags():
    """Google tag (GA4 + Ads) and Meta Pixel, built from site.config.json. Off in preview builds."""
    if PREVIEW:
        return ""
    ga4, ads, meta = TRK.get("ga4MeasurementId"), TRK.get("googleAdsId"), TRK.get("metaPixelId")
    out = []
    ids = [x for x in (ga4, ads) if x]
    if ids:
        out.append('<script async src="https://www.googletagmanager.com/gtag/js?id={}"></script>'.format(ids[0]))
        out.append("<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}"
                   "gtag('js',new Date());{}</script>".format("".join("gtag('config','{}');".format(i) for i in ids)))
    if meta:
        out.append("<script>!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?"
                   "n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;"
                   "n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;"
                   "s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script',"
                   "'https://connect.facebook.net/en_US/fbevents.js');"
                   "fbq('init','" + meta + "');fbq('track','PageView');</script>")
    conv = {}
    if ads and TRK.get("googleAdsFormLabel"):
        conv["form"] = ads + "/" + TRK["googleAdsFormLabel"]
    if ads and TRK.get("googleAdsCallLabel"):
        conv["call"] = ads + "/" + TRK["googleAdsCallLabel"]
    conv["meta"] = bool(meta)
    out.append("<script>window.GL_TRACK={};</script>".format(json.dumps(conv)))
    return "\n".join(out)


def head(c, langs, title, description, path, extra=""):
    if PREVIEW and "noindex" not in extra:
        extra += '<meta name="robots" content="noindex">'
    alts = "".join('<link rel="alternate" hreflang="{}" href="{}">'.format(
        x["code"], SITE["url"].rstrip("/") + lang_path(x["code"]) + path[len(lang_path(c["code"])):]) for x in langs) if len(langs) > 1 else ""
    return """<!doctype html>
<html lang="{htmllang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
{alts}
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta name="theme-color" content="#123B2E">
<link rel="icon" href="{base}/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400..600&family=Public+Sans:wght@400;600&display=swap">
<link rel="stylesheet" href="{css}">
{extra}
{tags}
<!-- Other tags: paste them into tracking/head.html. -->
{tracking}
</head>""".format(
        htmllang=esc(c["htmlLang"]), title=esc(title), desc=esc(description),
        canon=esc(SITE["url"].rstrip("/") + path), alts=alts, extra=extra,
        tags=tracking_tags(), tracking="" if PREVIEW else read_partial("head.html"), base=BASE, css=asset("styles.css"),
    )


def logo(home="/", label="home"):
    # "Golden Ledger Tax" -> Golden <em>Ledger</em> <small>Tax</small>
    w = B["name"].split()
    if len(w) >= 3:
        word = "{} <em>{}</em> <small>{}</small>".format(esc(w[0]), esc(" ".join(w[1:-1])), esc(w[-1]))
    elif len(w) == 2:
        word = "{} <em>{}</em>".format(esc(w[0]), esc(w[1]))
    else:
        word = esc(B["name"])
    return ('<a class="logo" href="{}" aria-label="{} {}">'
            '<svg class="logo__mark" viewBox="0 0 32 32" aria-hidden="true"><rect x="1" y="1" width="30" height="30" rx="3" fill="#123B2E"/>'
            '<path d="M7 11h18M7 16h18M7 21h18" stroke="#2E5A4A" stroke-width="1"/>'
            '<path d="M20 6v20" stroke="#B8892B" stroke-width="2"/></svg>'
            '<span>{}</span></a>').format(home, esc(B["name"]), label, word)


def header(c, langs, home_links=True):
    n = c["nav"]
    nav = ""
    if home_links:
        nav = ('<nav class="nav" aria-label="{}"><a href="#services">{}</a><a href="#how">{}</a>'
               '<a href="#about">{}</a><a href="#faq">{}</a><a href="#contact">{}</a></nav>').format(
            esc(n.get("mainLabel", "Main")), t(n["services"]), t(n["how"]), t(n["about"]), t(n["faq"]), t(n["contact"]))
    return """<a class="skip" href="#book-top">{skip}</a>
<header class="site-header">
  <div class="wrap site-header__in">
    {logo}
    {nav}
    <div class="site-header__end">
      {langs}
      <a class="header-call" href="{tel}" data-track="call_click">{phone}</a>
    </div>
  </div>
</header>""".format(skip=t(n["skip"]), logo=logo(href(lang_path(c["code"])), esc(n.get("homeLabel", "home"))), nav=nav, langs=lang_toggle(langs, c["code"], esc(n.get("languageLabel", "Language"))),
                     tel=TEL, phone=esc(B["phone"]))


def footer(c):
    f = c["footer"]
    return """<footer class="site-footer">
  <div class="wrap">
    <p class="site-footer__name">{name}</p>
    <p>{disc}</p>
    <p>&copy; {year} {name}. {rights} <a href="{privacy_href}">{privacy}</a></p>
  </div>
</footer>""".format(name=esc(B["name"]), disc=t(f["disclaimer"]), year=datetime.date.today().year,
                    rights=t(f["rights"]), privacy=t(f["privacy"]),
                    privacy_href=href(lang_path(c["code"]) + "privacy/"))


# ---------- pages ----------

def home(c, langs):
    h, s, hw, ab, rv, fq, ct = (c[k] for k in ("hero", "services", "how", "about", "reviews", "faq", "contact"))
    code = c["code"]

    text_btn = ('<a class="btn btn--ghost" href="{}" data-track="text_click">{}</a>'.format(SMS, t(h["text"]))
                if B.get("acceptsTexts") else "")

    rows = []
    for svc in CFG["services"]:
        price = svc.get("startingPrice")
        price_html = ('<span class="ledger__price"><small>{}</small> {}</span>'.format(t(s["from"]), esc(price))
                      if price else '<a class="ledger__price ledger__price--quote" href="#book-top">{}</a>'.format(t(s["quote"])))
        rows.append("""<li class="ledger__row">
  <div class="ledger__line"><h3>{name}</h3><span class="ledger__dots" aria-hidden="true"></span>{price}</div>
  <p>{desc}</p>
</li>""".format(name=esc(loc(svc["name"], code)), desc=esc(loc(svc["description"], code)), price=price_html))

    steps = "".join("""<li class="step"><span class="step__num">{:02d}</span><h3>{}</h3><p>{}</p></li>""".format(
        i + 1, t(st["title"]), t(st["body"])) for i, st in enumerate(hw["steps"]))

    if B.get("preparerPhoto"):
        portrait = '<img class="portrait" src="{}" alt="{}" width="320" height="400" loading="lazy">'.format(
            esc(B["preparerPhoto"]), esc(B["preparerName"]))
    else:
        initials = "".join(p[0] for p in (B["preparerName"].split()[:1] + B["preparerName"].split()[1:][-1:]))
        portrait = '<div class="portrait portrait--empty" aria-hidden="true"><span>{}</span></div>'.format(esc(initials))
    about_paras = "".join("<p>{}</p>".format(t(p)) for p in ab["paras"])

    review_cta = ('<a class="btn btn--ghost" href="{}" rel="noopener" target="_blank">{}</a>'.format(
        esc(B["googleReviewUrl"]), t(rv["cta"])) if B.get("googleReviewUrl") else "")

    faq = "".join("""<details class="faq__item"><summary>{}</summary><p>{}</p></details>""".format(
        t(i["q"]), t(i["a"])) for i in fq["items"])

    if SHOW_ADDR:
        a = B["address"]
        where = "{}<br>{}, {} {}".format(esc(a["street"]), esc(a["city"]), esc(a["state"]), esc(a["zip"]))
    else:
        where = t(ct["byAppointment"])
    email_row = ('<div><dt>{}</dt><dd><a href="mailto:{e}">{e}</a></dd></div>'.format(t(ct["email"]), e=esc(B["email"]))
                 if B.get("email") else "")
    mq = map_query()
    map_src = "https://www.google.com/maps?q={}&hl={}&output=embed".format(quote_plus(mq), code)

    area = ", ".join(local_name(c, x) for x in B["serviceArea"])

    body = """
<body{preview}>
{tracking_body}
{header}
<main>
  <section class="hero" aria-labelledby="hero-title">
    <div class="wrap hero__grid">
      <div class="hero__copy">
        <p class="eyebrow">{eyebrow}</p>
        <h1 id="hero-title">{h_title}</h1>
        <p class="hero__lede">{lede}</p>
        <div class="hero__actions">
          <a class="btn btn--ink" href="{tel}" data-track="call_click">{call}</a>
          {text_btn}
        </div>
      </div>
      <div class="hero__form">{form_top}</div>
    </div>
  </section>

  <section class="section" id="services" aria-labelledby="services-title">
    <div class="wrap">
      <p class="kicker">{s_kicker}</p>
      <h2 id="services-title">{s_title}</h2>
      <p class="section__intro">{s_intro}</p>
      <ul class="ledger">{rows}</ul>
      <p class="ledger__cta"><a class="btn btn--brass" href="#book-top">{s_cta}</a></p>
    </div>
  </section>

  <section class="section section--tint" id="how" aria-labelledby="how-title">
    <div class="wrap">
      <p class="kicker">{hw_kicker}</p>
      <h2 id="how-title">{hw_title}</h2>
      <div class="modes"><span>{local}</span><span>{remote}</span></div>
      <ol class="steps">{steps}</ol>
    </div>
  </section>

  <section class="section" id="about" aria-labelledby="about-title">
    <div class="wrap about">
      {portrait}
      <div>
        <p class="kicker">{ab_kicker}</p>
        <h2 id="about-title">{ab_title}</h2>
        {about_paras}
        <p class="badge">{badge}</p>
      </div>
    </div>
  </section>

  <section class="section section--tint" id="reviews" aria-labelledby="reviews-title">
    <div class="wrap">
      <p class="kicker">{rv_kicker}</p>
      <h2 id="reviews-title">{rv_title}</h2>
      <div class="reviews-empty">
        <p>{rv_empty}</p>
        {review_cta}
      </div>
    </div>
  </section>

  <section class="section" id="faq" aria-labelledby="faq-title">
    <div class="wrap wrap--narrow">
      <p class="kicker">{fq_kicker}</p>
      <h2 id="faq-title">{fq_title}</h2>
      <div class="faq">{faq}</div>
    </div>
  </section>

  <section class="section section--ink" id="contact" aria-labelledby="contact-title">
    <div class="wrap contact">
      <div>
        <p class="kicker">{ct_kicker}</p>
        <h2 id="contact-title">{ct_title}</h2>
        <dl class="facts">
          <div><dt>{ct_phone}</dt><dd><a href="{tel}" data-track="call_click">{phone}</a>{text_note}</dd></div>
          {email_row}
          <div><dt>{ct_location}</dt><dd>{where}<br><span class="muted">{remote_note}</span><br><span class="muted">{area}</span></dd></div>
          <div><dt>{ct_hours}</dt><dd>{hours}</dd></div>
          <div><dt>{ct_langs}</dt><dd>{langs_spoken}</dd></div>
        </dl>
        <iframe class="map" title="{map_title}" src="{map_src}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
      </div>
      <div>{form_bottom}</div>
    </div>
  </section>
</main>
{footer}
<div class="mobile-bar">
  <a class="btn btn--ink" href="{tel}" data-track="call_click">{mb_call}</a>
  <a class="btn btn--brass" href="#book-top">{mb_book}</a>
</div>
<script src="{js}" defer></script>
</body>
</html>
""".format(
        tracking_body=read_partial("body-start.html"), js=asset("main.js"), preview=PREVIEW_ATTR,
        header=header(c, langs),
        eyebrow=t(h["eyebrow"]), h_title=t(h["title"]), lede=t(h["lede"]),
        tel=TEL, call=t(h["call"]), text_btn=text_btn, phone=esc(B["phone"]),
        form_top=booking_form(c, "top"), form_bottom=booking_form(c, "bottom"),
        s_kicker=t(s["kicker"]), s_title=t(s["title"]), s_intro=t(s["intro"]), s_cta=t(s["cta"]), rows="".join(rows),
        hw_kicker=t(hw["kicker"]), hw_title=t(hw["title"]), local=t(hw["local"]),
        remote=t(hw["remote"]), steps=steps,
        portrait=portrait, ab_kicker=t(ab["kicker"]), ab_title=t(ab["title"]),
        about_paras=about_paras, badge=t(ab["badge"]),
        rv_kicker=t(rv["kicker"]), rv_title=t(rv["title"]), rv_empty=t(rv["empty"]), review_cta=review_cta,
        fq_kicker=t(fq["kicker"]), fq_title=t(fq["title"]), faq=faq,
        ct_kicker=t(ct["kicker"]), ct_title=t(ct["title"]), ct_phone=t(ct["phone"]),
        text_note=('<br><span class="muted">{}</span>'.format(t(ct["textNote"])) if B.get("acceptsTexts") else ""),
        email_row=email_row, ct_location=t(ct["location"]), where=where,
        remote_note=t(ct["remoteNote"]) if B.get("remoteNationwide") else "",
        area=esc(area), ct_hours=t(ct["hours"]), hours=esc(loc(B["hours"], code)),
        ct_langs=t(ct["languages"]), langs_spoken=esc(", ".join(local_name(c, x) for x in B["languagesSpoken"])),
        map_title=esc(fill(ct["mapTitle"]).replace("{where}", mq)), map_src=esc(map_src),
        footer=footer(c), mb_call=t(c["mobileBar"]["call"]), mb_book=t(c["mobileBar"]["book"]),
    )
    m = c["meta"]
    path = lang_path(code)
    return head(c, langs, fill(m["title"]), fill(m["description"]), path, schema(c, fq["items"])) + body


def thanks(c, langs):
    th = c["thanks"]
    path = lang_path(c["code"]) + "thanks/"
    return head(c, langs, fill(th["title"]) + " | " + B["name"], fill(th["body"]), path,
                '<meta name="robots" content="noindex">') + """
<body class="thanks-page" data-page="thanks"{preview}>
{tracking_body}
{header}
<main class="section">
  <div class="wrap wrap--narrow thanks">
    <h1>{title}</h1>
    <p>{body}</p>
    <p><a class="btn btn--ink" href="{tel}" data-track="call_click">{call}</a></p>
    <p><a href="{home}">{back}</a></p>
  </div>
</main>
{footer}
<!-- Ad conversion tracking: this page loads only after a form is sent, so use its URL (/thanks/) as your conversion goal. -->
{conversion}
<script src="{js}" defer></script>
</body>
</html>
""".format(tracking_body=read_partial("body-start.html"), header=header(c, langs, home_links=False),
           title=t(th["title"]), body=t(th["body"]), tel=TEL, call=t(c["hero"]["call"]),
           home=href(lang_path(c["code"])), js=asset("main.js"), preview=PREVIEW_ATTR, back=t(th["back"]), footer=footer(c),
           conversion="" if PREVIEW else read_partial("thanks-conversion.html"))


def privacy(c, langs):
    pv = c["privacy"]
    path = lang_path(c["code"]) + "privacy/"
    secs = "".join("<h2>{}</h2><p>{}</p>".format(t(x["h"]), t(x["p"])) for x in pv["sections"])
    return head(c, langs, fill(pv["title"]) + " | " + B["name"], fill(pv["title"]), path) + """
<body class="thanks-page"{preview}>
{header}
<main class="section">
  <div class="wrap wrap--narrow prose">
    <h1>{title}</h1>
    <p class="muted">{updated}</p>
    {secs}
  </div>
</main>
{footer}
<script src="{js}" defer></script>
</body>
</html>
""".format(preview=PREVIEW_ATTR, header=header(c, langs, home_links=False), title=t(pv["title"]),
           updated=esc(fill(pv["updated"]).replace("{date}", month_year(c))),
           secs=secs, footer=footer(c), js=asset("main.js"))


def main():
    langs = []
    for p in sorted((ROOT / "content").glob("*.json")):
        langs.append(load(p))
    langs.sort(key=lambda c: (c["code"] != DEFAULT_LANG, c["code"]))

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "public", DIST)

    urls = []
    for c in langs:
        base = DIST / lang_path(c["code"]).strip("/")
        (base / "thanks").mkdir(parents=True, exist_ok=True)
        (base / "privacy").mkdir(parents=True, exist_ok=True)
        (base / "privacy" / "index.html").write_text(privacy(c, langs), encoding="utf-8")
        (base / "index.html").write_text(home(c, langs), encoding="utf-8")
        (base / "thanks" / "index.html").write_text(thanks(c, langs), encoding="utf-8")
        urls.append(SITE["url"].rstrip("/") + lang_path(c["code"]))

    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join("  <url><loc>{}</loc></url>\n".format(esc(u)) for u in urls) + "</urlset>\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: {}/sitemap.xml\n".format(SITE["url"].rstrip("/")), encoding="utf-8")

    print("Built {} language(s) into dist/: {}".format(len(langs), ", ".join(c["code"] for c in langs)))


if __name__ == "__main__":
    main()
