# VertLab Website (`vertlab.app`)

Official marketing website, SEO editorial blog, and free interactive vertical jump calculators for **VertLab** — *Measure. Train. Elevate.*

## Site Architecture

- `index.html` — Marketing landing page (`https://vertlab.app/`)
- `styles.css` & `assets/blog.css` — Shared white-and-athletic-red design system
- `script.js` — Interactive hero phones, flight-time physics demo, LeCoach report preview, waitlist, and support helpers
- `privacy/`, `support/`, `terms/`, `delete-account/` — Legal, OpenAI AI consent disclosures, Support & FAQ, and account deletion pages
- `assets/tools.js` — Client-side interactive calculators for all 7 free tools
- `blog/` — Static SEO blog hub (`/blog/`), 5 pillar landing pages, and 15 peer-reviewed-reference articles:
  - `/blog/vertical-jump-training/`
  - `/blog/vertical-jump-measurement/`
  - `/blog/dunking/`
  - `/blog/jump-biomechanics/`
  - `/blog/athletic-performance/`
- `tools/` — Free interactive tools hub (`/tools/`) + 7 dedicated calculator pages:
  - `/tools/vertical-jump-calculator/`
  - `/tools/dunk-calculator/`
  - `/tools/airtime-calculator/`
  - `/tools/vertical-jump-percentile-calculator/`
  - `/tools/standing-reach-calculator/`
  - `/tools/vertical-jump-program-generator/`
  - `/tools/jump-power-calculator/`
- `sitemap.xml` & `robots.txt` — Crawlability and indexing configuration

## Publishing New Blog Articles

All blog articles are authored as modular Markdown files so new guides (basketball-specific training, volleyball jump programs, exercise demonstrations, etc.) can be published in seconds:

1. Create a new Markdown file in `content/articles/` with frontmatter:
   ```markdown
   ---
   title: "Your Article Title"
   description: "Unique SEO meta description."
   slug: "your-url-slug"
   pillar: "vertical-jump-training"
   ---
   ```
2. Regenerate all static HTML pages, pillar hubs, related-article clusters, and `sitemap.xml`:
   ```bash
   python3 scripts/build_site.py
   ```
3. Commit and push to `main` — GitHub Pages / static hosts deploy directly with zero runtime dependencies.


## Website analytics — December 14, 2026

Existing GA4 stream: G-ZSNW5ZJGZ2 (no new property created). Optional analytics uses the same short cookie notice as Gratefuller, equal Accept/Decline actions, and no global analytics preferences button. Visitors can reopen choices through Cookie settings on the Privacy page. Respect existing accepted/declined choices and Global Privacy Control. Withdrawal disables GA, removes GA cookies and suppresses waitlist lead events; URL/referrer query strings and submitted email/form contents are not sent. All pages load analytics.js?v=2.

Verified JavaScript syntax and browser accept/decline/withdraw/reload flows. GA script is absent before consent and after withdrawal/reload, present after acceptance. Waitlist storage endpoint remains unchanged.
