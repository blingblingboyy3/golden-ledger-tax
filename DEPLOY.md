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

- Paste your GA4 / Google Ads / Meta Pixel base tags into `tracking/head.html`.
- Paste conversion snippets (Google Ads conversion, Meta `Lead`) into
  `tracking/thanks-conversion.html`. That file only goes on the thank-you
  page, so each visit there is one lead. In Google Ads you can also simply set
  a conversion on the URL `/thanks/`.
- The page also sends `call_click`, `text_click` and `form_submit` events,
  which you can mark as conversions in GA4 or Google Tag Manager.

Commit and push after editing; Netlify rebuilds automatically.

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
