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
