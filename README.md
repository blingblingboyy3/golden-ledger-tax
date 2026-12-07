# Golden Ledger Tax website

A one-page static site for a tax preparer in Allentown, PA. No framework; a small
Python script (standard library only) turns the config and wording files into
plain HTML in `dist/`.

## What to edit

| To change… | Edit |
|---|---|
| Name, phone, email, address, hours, languages, services and prices | `site.config.json` |
| Page wording (headlines, FAQ, about text, form labels) | `content/en.json` |
| Colors and layout | `public/styles.css` |
| Google Analytics / Google Ads / Meta Pixel IDs | `site.config.json` → `tracking` (see DEPLOY.md step 4) |
| Any other tracking tag (Bing, call tracking) | `tracking/head.html` |

Common changes in `site.config.json`:

- **Add a price:** set `"startingPrice": "$150"` on a service. It shows as "From $150".
  Leave it `""` to show "Call for a quote".
- **Show the street address and map pin:** fill in `address` and set
  `"showStreetAddress": true`. While it's `false`, the site shows
  "Allentown, PA · by appointment" and a map of Allentown.
- **Add a photo of Juan:** put the image in `public/` (for example `public/juan.jpg`)
  and set `"preparerPhoto": "/juan.jpg"`.
- **Reviews:** once there's a Google Business Profile, put its review link in
  `googleReviewUrl` to show a "Leave a review" button. Add real reviews only.
- **Hours:** change `"hours": { "en": "Mon–Fri 9–6, Sat 10–2" }`.
- **Your domain:** once connected, change `site.url` so Google gets the right links.

## Adding Spanish

1. Copy `content/en.json` to `content/es.json`.
2. Change `"code": "es"`, `"short": "ES"`, `"htmlLang": "es-US"` and translate every value.
3. In `site.config.json`, add `"es": "..."` next to each `"en": "..."` (service names,
   descriptions, hours), and add `"Spanish"` to `languagesSpoken`.

The build then creates `/es/` with the EN | ES toggle in the header, the right
`hreflang` tags, and a Spanish thank-you page. Nothing else to change.

## Preview on your computer

```bash
python3 build.py
```

```bash
python3 -m http.server 8000 --directory dist
```

Then open http://localhost:8000. The form only sends once the site is on Netlify.

## Wording rules (keep these when editing)

- Juan is a tax professional with an IRS PTIN. Don't call him a CPA, enrolled
  agent, certified, or licensed.
- No refund amounts, "maximum refund," or "biggest refund" claims.
- No invented reviews or testimonials.

Deploying and connecting a domain: see [DEPLOY.md](DEPLOY.md).
