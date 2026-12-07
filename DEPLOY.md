# Deploying the site (free) and connecting a domain

The site deploys on **Netlify's free plan** from a GitHub repo. Every time you
push a change to GitHub, Netlify rebuilds and publishes it within about a minute.

Why Netlify and not Cloudflare Pages: Netlify Forms receives the booking form
and emails it to you with no extra service (the free plan allows 100 submissions
a month). Cloudflare Pages can host the site too, but the form would need a
third-party form service.

---

## 1. Put the code on GitHub

Create an empty **private** repository on github.com (for example
`golden-ledger-tax`, without a README). Then, from this project folder:

```bash
git init -b main
```

```bash
git add . && git commit -m "Golden Ledger Tax website"
```

```bash
git remote add origin https://github.com/YOUR-USERNAME/golden-ledger-tax.git
```

```bash
git push -u origin main
```

(If you prefer clicking to typing, GitHub Desktop does the same thing:
File → Add local repository → Publish repository.)

## 2. Connect it to Netlify

1. Sign up at netlify.com with your GitHub account.
2. **Add new site → Import an existing project → GitHub**, and pick the repo.
3. Netlify reads `netlify.toml` and fills in the settings:
   build command `python3 build.py`, publish directory `dist`. Click **Deploy**.
4. Your site is live at something like `random-name-123.netlify.app`. Under
   **Site configuration → Change site name** you can make it
   `golden-ledger-tax.netlify.app`.
5. Put that address in `site.config.json` → `site.url`, then commit and push.

## 3. Turn on the booking form

1. In Netlify: **Forms → Enable form detection**, then go to **Deploys → Trigger
   deploy** so Netlify finds the form.
2. A form called **booking** should now show under Forms. Every submission is
   saved there, even before email is set up.
3. When you have an email address: **Site configuration → Notifications →
   Emails and webhooks → Form submission notifications → Add notification →
   Email notification**, form `booking`, and the owner's email.
4. Test it: send the form from your phone and check that it shows up.
   Each submission includes `placement` (top or bottom form) and `language`.

Spam is handled by a hidden honeypot field plus Netlify's built-in filter.
Flagged submissions sit under Forms → Spam submissions, so check there now and then.

## 4. Analytics and ad tracking

Tracking is already built in. You only paste IDs into `site.config.json`
under `"tracking"`; there's no code to copy. Blank IDs mean that tag is off.
The GitHub Pages preview never loads tags, so it can't pollute your data.

### What gets tracked

| What happens | Google Analytics | Google Ads | Meta |
|---|---|---|---|
| Tap on a call button | `call_click` | call conversion | `Contact` |
| Tap on "Text us" | `text_click` | | |
| Form sent, thank-you page shown | `generate_lead` | form conversion | `Lead` |

A lead is counted once per form sent. Reloading the thank-you page or
opening `/thanks/` directly doesn't count.

Every booking in Netlify also shows where it came from: `utm_source`,
`utm_medium`, `utm_campaign`, `utm_term` (the keyword), `gclid` (Google ad
click), `fbclid` (Facebook click), the landing page, and the referring site.
That source is remembered for 90 days, so someone who clicks an ad and comes
back a week later to book still shows the ad.

### Where to get each ID

1. **GA4** (analytics.google.com): create a property and a Web data stream for
   your site. Copy the **Measurement ID** (`G-XXXXXXX`) into `ga4MeasurementId`.
2. **Google Ads** (ads.google.com): go to Goals → Conversions → New conversion
   action → Website, choose to **set it up manually**, and create two actions:
   - "Booking form" (category: Submit lead form; count: One)
   - "Call button click" (category: Phone call lead; count: One)

   Each one shows a tag snippet with `send_to: 'AW-123456789/AbC_dEfGh'`. The
   `AW-123456789` part goes in `googleAdsId`. The part after the slash goes in
   `googleAdsFormLabel` or `googleAdsCallLabel`.
3. **Calls straight from the ad** (people who tap the number on the ad itself
   never reach the site): in Google Ads, add a **call asset** and turn on
   call reporting, then set a conversion for calls lasting **60 seconds or more**.
   This lives entirely inside Google Ads, with nothing on the site.
4. **Meta Pixel** (business.facebook.com → Events Manager): create a dataset/pixel
   for the website and copy its numeric ID into `metaPixelId`.
5. **Link GA4 and Google Ads** (GA4 → Admin → Google Ads links), and turn on
   **auto-tagging** in Google Ads (Admin → Account settings) so `gclid` is
   added to ad clicks.

Commit and push after editing; Netlify rebuilds automatically.

### Check it works (after the site is on Netlify)
- **Google:** use Tag Assistant (tagassistant.google.com), open your site, tap
  Call, and send a test booking. You should see `call_click`, the two
  `conversion` events, and `generate_lead`.
- **Meta:** use the Meta Pixel Helper browser extension, or Events Manager → Test events.
- **Netlify:** open your test booking under Forms and check that the `utm_*`
  fields filled in. Test with a link like
  `https://YOUR-SITE/?utm_source=test&utm_campaign=check`.
- Delete the test booking afterward. In Google Ads, a conversion shows as
  "Recording" within about a day.

### Ad links
Google Ads adds `gclid` on its own when auto-tagging is on. For Meta and
anything else, end your ad's link with UTM tags, for example:
`?utm_source=facebook&utm_medium=paid&utm_campaign=itin-jan`

### Privacy page
The site has a privacy page at `/privacy/`, linked in the footer. Google
Analytics, Google Ads, and Meta all require one. It's a plain-language
starting point, not legal advice, so have someone review it if you have
questions about what applies to you.

---

## 5. Connecting a custom domain (when it's ready)

### Buy the domain
Any registrar works: Cloudflare Registrar, Porkbun, Namecheap, Squarespace
Domains, or Netlify itself. Something like `goldenledgertax.com`.

### Option A: let Netlify manage DNS (simplest)
1. Netlify → **Domain management → Add a domain** → enter `goldenledgertax.com`.
2. Choose **Set up Netlify DNS**. Netlify shows four name servers
   (like `dns1.p01.nsone.net`).
3. At your registrar, find **Nameservers**, switch to **Custom**, and paste those four.
4. Wait. It usually takes under an hour, but can take up to 48 hours.
   Netlify then issues the free HTTPS certificate on its own.

Use this if you won't need the registrar's email or other DNS records, or if
you're fine re-adding them in Netlify.

### Option B: keep DNS at your registrar
1. Netlify → **Domain management → Add a domain** → enter `goldenledgertax.com`
   and choose to keep your current DNS.
2. At your registrar's DNS settings, add:

   | Type  | Name / Host | Value |
   |-------|-------------|-------|
   | A     | `@`         | `75.2.60.5` |
   | CNAME | `www`       | `golden-ledger-tax.netlify.app` |

   Netlify shows the exact values on the domain screen; use those if they differ.
3. Back in Netlify, **Verify DNS configuration**. HTTPS turns on automatically
   once the records are live.

### After the domain works
1. Set `www` or no-`www` as primary in Netlify (it redirects the other one).
2. Update `site.url` in `site.config.json` to `https://goldenledgertax.com`,
   then commit and push.
3. Add the domain to **Google Search Console** and submit
   `https://goldenledgertax.com/sitemap.xml`.
4. Create or update the **Google Business Profile** with the same name, phone,
   and website. For "tax preparer Allentown PA" searches, the Business Profile
   matters as much as the website.

### Business email on the domain
For an address like `juan@goldenledgertax.com`, use Google Workspace,
Zoho Mail (has a free tier), or the registrar's email forwarding. Each gives
you MX records to add to DNS (in Netlify DNS for Option A, at the registrar for
Option B). Then put the address in `business.email` and in the Netlify form
notification.
