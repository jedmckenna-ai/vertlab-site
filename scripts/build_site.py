#!/usr/bin/env python3
"""
VertLab Static Blog & Interactive SEO Tools Builder
---------------------------------------------------
Reads modular Markdown articles from content/articles/*.md, pillar configs from
content/pillars.json, and tool definitions from content/tools_data.json to generate:
  - /blog/index.html (Central 5-pillar blog hub)
  - /blog/<pillar>/index.html (5 pillar landing pages)
  - /blog/<pillar>/<slug>/index.html (All articles with Article + BreadcrumbList + FAQPage JSON-LD)
  - /tools/index.html (Interactive calculators hub)
  - /tools/<tool-slug>/index.html (7 free interactive SEO tool pages)
  - /sitemap.xml and /robots.txt

Run after adding or editing any Markdown article:
    python3 scripts/build_site.py
"""

from __future__ import annotations

import html
import json
import math
import re
from pathlib import Path
from typing import Dict, List, Tuple

SITE_URL = "https://vertlab.app"
ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
ARTICLES_DIR = CONTENT_DIR / "articles"
PUBLISH_DATE = "2026-12-01"
PUBLISH_DATE_HUMAN = "December 1, 2026"

# Verified peer-reviewed reference catalog (formatted cleanly when cited)
VERIFIED_REFS: Dict[str, str] = {
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC12131147/": (
        "Ma, S., Xu, Y., & Xu, S. (2025). Effects of Physical Training Programs on Healthy Athletes' "
        "Vertical Jump Height: A Systematic Review With Meta-Analysis. Journal of Sports Science & Medicine, "
        "24(2), 236–257."
    ),
    "https://pubmed.ncbi.nlm.nih.gov/17347316/": (
        "Markovic, G. (2007). Does plyometric training improve vertical jump height? A meta-analytical review. "
        "British Journal of Sports Medicine, 41(6), 349–355."
    ),
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC10656545/": (
        "Gençoğlu, C., Ulupınar, S., Özbay, S., et al. (2023). Validity and reliability of 'My Jump app' to assess "
        "vertical jump performance: a meta-analytic review. Scientific Reports, 13, 20137."
    ),
    "https://pubmed.ncbi.nlm.nih.gov/10211854/": (
        "Sayers, S. P., Harackiewicz, D. V., Harman, E. A., Frykman, P. N., & Rosenstein, M. T. (1999). "
        "Cross-validation of three jump power equations. Medicine & Science in Sports & Exercise, 31(4), 572–577."
    ),
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC3827754/": (
        "Tessier, J. F., et al. (2013). Lower-Limb Power cannot be Estimated Accurately from Vertical Jump Tests. "
        "Journal of Human Kinetics, 38(1), 5–13."
    ),
    "https://pmc.ncbi.nlm.nih.gov/articles/PMC5912202/": (
        "Yingling, V. R., Castro, D. A., Duong, J. T., Malpartida, F. J., Usher, J. R., & O, J. (2018). "
        "The reliability of vertical jump tests between the Vertec and My Jump phone application. PeerJ, 6, e4669."
    ),
    "https://pubmed.ncbi.nlm.nih.gov/15519601/": (
        "Lees, A., Vanrenterghem, J., & De Clercq, D. (2004). Understanding how an arm swing enhances performance "
        "in the vertical jump. Journal of Biomechanics, 37(12), 1929–1940."
    ),
    "https://pubmed.ncbi.nlm.nih.gov/26838985/": (
        "Suchomel, T. J., Nimphius, S., & Stone, M. H. (2016). The Importance of Muscular Strength in Athletic "
        "Performance. Sports Medicine, 46(10), 1419–1449."
    ),
    "https://pubs.aip.org/aapt/ajp/article/69/11/1198/529369/Analysis-of-standing-vertical-jumps-using-a-force": (
        "Linthorne, N. P. (2001). Analysis of standing vertical jumps using a force platform. "
        "American Journal of Physics, 69(11), 1198–1204."
    ),
}


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    return re.sub(r"[\s-]+", "-", s)


def parse_frontmatter(raw: str) -> Tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw.strip(), re.S)
    if not m:
        return {}, raw
    fm_text, body = m.group(1), m.group(2).strip()
    meta: dict = {}
    for line in fm_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            try:
                meta[k] = json.loads(v)
            except Exception:
                meta[k] = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
        elif v.lower() in ("true", "false"):
            meta[k] = v.lower() == "true"
        else:
            meta[k] = v.strip('"').strip("'")
    return meta, body


def render_inline(text: str, rel_prefix: str) -> str:
    # Escape HTML first, then apply inline markdown tokens safely
    out = html.escape(text, quote=False)

    # Inline code
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)

    # Markdown links [label](url)
    def repl_link(match: re.Match) -> str:
        label, href = match.group(1), match.group(2)
        if href.startswith("http://") or href.startswith("https://"):
            return f'<a href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'
        if href.startswith("/"):
            # Convert site-root links to relative links so both custom domains and GitHub Pages subpaths work
            clean = href.lstrip("/")
            resolved = f"{rel_prefix}{clean}" if clean else f"{rel_prefix}"
            return f'<a href="{resolved}">{label}</a>'
        return f'<a href="{href}">{label}</a>'

    out = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, out)
    # Bold & Italic
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", out)
    return out


def markdown_to_html(md_body: str, rel_prefix: str) -> Tuple[str, List[Tuple[str, str]], List[str]]:
    """
    Converts Markdown article body to clean semantic HTML, extracting:
      - TOC entries: list of (id, heading_text) for H2 headings
      - References: list of citation URLs under '## Research references'
    """
    lines = md_body.splitlines()
    html_parts: List[str] = []
    toc: List[Tuple[str, str]] = []
    refs: List[str] = []
    in_refs = False
    i = 0

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Skip leading H1 (rendered in article header)
        if stripped.startswith("# ") and not stripped.startswith("## "):
            i += 1
            continue

        # H2
        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            if heading.lower() in ("research references", "references"):
                in_refs = True
                i += 1
                continue
            in_refs = False
            # Skip raw markdown "Explore more" if builder adds structured related cards below
            hid = slugify(heading)
            toc.append((hid, heading))
            html_parts.append(f'<h2 id="{hid}">{render_inline(heading, rel_prefix)}</h2>')
            i += 1
            continue

        # H3
        if stripped.startswith("### "):
            heading = stripped[4:].strip()
            html_parts.append(f"<h3>{render_inline(heading, rel_prefix)}</h3>")
            i += 1
            continue

        # References section URLs
        if in_refs:
            m_url = re.search(r"(https?://\S+)", stripped)
            if m_url:
                refs.append(m_url.group(1).rstrip(")."))
            i += 1
            continue

        # Blockquote -> Callout box
        if stripped.startswith("> "):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quote_lines.append(lines[i].strip()[2:])
                i += 1
            html_parts.append(
                f'<div class="callout-box"><p>{render_inline(" ".join(quote_lines), rel_prefix)}</p></div>'
            )
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            body_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                body_rows.append(cells)
                i += 1
            thead = "".join(f"<th>{render_inline(c, rel_prefix)}</th>" for c in header_cells)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{render_inline(c, rel_prefix)}</td>" for c in row) + "</tr>"
                for row in body_rows
            )
            html_parts.append(
                f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>'
            )
            continue

        # Unordered list
        if stripped.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            lis = "".join(f"<li>{render_inline(item, rel_prefix)}</li>" for item in items)
            html_parts.append(f"<ul>{lis}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            lis = "".join(f"<li>{render_inline(item, rel_prefix)}</li>" for item in items)
            html_parts.append(f"<ol>{lis}</ol>")
            continue

        # Paragraph
        para_lines = [stripped]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "- ", "|", "> "))
            and not re.match(r"^\d+\.\s+", lines[i].strip())
        ):
            para_lines.append(lines[i].strip())
            i += 1
        text = " ".join(para_lines)
        # Skip legacy single-line CTA footer from raw draft (rendered cleanly as rich CTA card)
        if text.startswith("**Measure. Train. Elevate.**"):
            continue
        html_parts.append(f"<p>{render_inline(text, rel_prefix)}</p>")

    return "\n".join(html_parts), toc, refs


def render_header(rel_prefix: str, active_nav: str) -> str:
    def cls(name: str) -> str:
        return "nav-link active" if active_nav == name else "nav-link"

    return f"""  <header class="site-header">
    <div class="wrap nav-inner">
      <a href="{rel_prefix}" class="brand-link" aria-label="VertLab Home">
        <img src="{rel_prefix}assets/vertlab-logo.png" alt="VertLab logo" width="48" height="48" />
        <span>Vert<em>Lab</em></span>
      </a>

      <nav aria-label="Primary Navigation">
        <ul class="nav-menu">
          <li class="nav-item"><a href="{rel_prefix}" class="{cls('home')}">Home</a></li>
          <li class="nav-item"><a href="{rel_prefix}#how-it-works" class="{cls('how')}">How It Works</a></li>
          <li class="nav-item"><a href="{rel_prefix}#features" class="{cls('features')}">Features</a></li>
          <li class="nav-item has-mega">
            <a href="{rel_prefix}blog/" class="{cls('blog')}" aria-haspopup="true">
              Blog
              <svg class="chevron" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true">
                <path d="M2.5 4.5L6 8L9.5 4.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </a>
            <div class="mega-menu" role="region" aria-label="Blog Pillars">
              <div class="mega-grid">
                <div class="mega-col">
                  <a href="{rel_prefix}blog/vertical-jump-training/" class="mega-heading">Jump Training</a>
                  <ul class="mega-links">
                    <li><a href="{rel_prefix}blog/vertical-jump-training/how-to-increase-vertical-jump/"><span class="mega-link-title">How to Increase Your Vertical</span><span class="mega-link-sub">Complete training blueprint</span></a></li>
                    <li><a href="{rel_prefix}blog/vertical-jump-training/best-vertical-jump-exercises/"><span class="mega-link-title">10 Best Jump Exercises</span><span class="mega-link-sub">Sets, reps &amp; progression</span></a></li>
                    <li><a href="{rel_prefix}blog/vertical-jump-training/12-week-vertical-jump-program/"><span class="mega-link-title">12-Week Jump Program</span><span class="mega-link-sub">Weekly strength &amp; plyos</span></a></li>
                  </ul>
                </div>
                <div class="mega-col">
                  <a href="{rel_prefix}blog/vertical-jump-measurement/" class="mega-heading">Measurement</a>
                  <ul class="mega-links">
                    <li><a href="{rel_prefix}blog/vertical-jump-measurement/how-to-measure-vertical-jump/"><span class="mega-link-title">Measure Accurately</span><span class="mega-link-sub">Wall, mat, force plate &amp; phone</span></a></li>
                    <li><a href="{rel_prefix}blog/vertical-jump-measurement/what-is-a-good-vertical-jump/"><span class="mega-link-title">Good Vertical Benchmarks</span><span class="mega-link-sub">By age, gender &amp; protocol</span></a></li>
                    <li><a href="{rel_prefix}blog/vertical-jump-measurement/measure-vertical-jump-with-phone/"><span class="mega-link-title">Measure With Your Phone</span><span class="mega-link-sub">120–240 FPS flight-time guide</span></a></li>
                  </ul>
                </div>
                <div class="mega-col">
                  <a href="{rel_prefix}blog/dunking/" class="mega-heading">Dunking</a>
                  <ul class="mega-links">
                    <li><a href="{rel_prefix}blog/dunking/how-to-dunk-a-basketball/"><span class="mega-link-title">How to Dunk a Basketball</span><span class="mega-link-sub">Reach, approach &amp; drills</span></a></li>
                    <li><a href="{rel_prefix}blog/dunking/how-high-to-jump-to-dunk/"><span class="mega-link-title">Height Needed to Dunk</span><span class="mega-link-sub">Standing reach &amp; clearance math</span></a></li>
                    <li><a href="{rel_prefix}blog/dunking/one-foot-vs-two-foot-jumping/"><span class="mega-link-title">One-Foot vs. Two-Foot</span><span class="mega-link-sub">Pick &amp; train your best takeoff</span></a></li>
                  </ul>
                </div>
                <div class="mega-col">
                  <a href="{rel_prefix}blog/jump-biomechanics/" class="mega-heading">Biomechanics</a>
                  <ul class="mega-links">
                    <li><a href="{rel_prefix}blog/jump-biomechanics/science-of-vertical-jumping/"><span class="mega-link-title">Science of Vertical Jumping</span><span class="mega-link-sub">Impulse, SSC &amp; takeoff velocity</span></a></li>
                    <li><a href="{rel_prefix}blog/jump-biomechanics/improve-vertical-jump-technique/"><span class="mega-link-title">Improve Jump Technique</span><span class="mega-link-sub">Arm swing, depth &amp; extension</span></a></li>
                    <li><a href="{rel_prefix}blog/jump-biomechanics/penultimate-step/"><span class="mega-link-title">The Penultimate Step</span><span class="mega-link-sub">Momentum conversion drills</span></a></li>
                  </ul>
                </div>
                <div class="mega-col">
                  <a href="{rel_prefix}blog/athletic-performance/" class="mega-heading">Performance</a>
                  <ul class="mega-links">
                    <li><a href="{rel_prefix}blog/athletic-performance/explosive-athletic-power/"><span class="mega-link-title">Explosive Athletic Power</span><span class="mega-link-sub">Strength, speed &amp; RFD</span></a></li>
                    <li><a href="{rel_prefix}blog/athletic-performance/strong-but-cant-jump-high/"><span class="mega-link-title">Strong but Can't Jump?</span><span class="mega-link-sub">Fix strength-to-jump transfer</span></a></li>
                    <li><a href="{rel_prefix}blog/athletic-performance/vertical-jump-plateau/"><span class="mega-link-title">Fix a Jump Plateau</span><span class="mega-link-sub">Fatigue, gaps &amp; adjustments</span></a></li>
                  </ul>
                </div>
              </div>
              <div class="mega-footer">
                <a href="{rel_prefix}blog/">Browse All 15 Guides →</a>
                <a href="{rel_prefix}tools/">7 Free Vertical Jump Calculators →</a>
              </div>
            </div>
          </li>
          <li class="nav-item"><a href="{rel_prefix}tools/" class="{cls('tools')}">Tools</a></li>
          <li class="nav-item"><a href="{rel_prefix}#contact" class="nav-link">Support</a></li>
        </ul>
      </nav>

      <a href="{rel_prefix}#early-access" class="btn btn-primary nav-cta">Get Early Access</a>

      <button id="mobile-menu-toggle" class="mobile-toggle" aria-label="Toggle menu" aria-expanded="false" aria-controls="mobile-drawer">
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
          <path d="M3 5H17M3 10H17M3 15H17" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
        </svg>
      </button>
    </div>

    <div id="mobile-drawer" class="mobile-drawer">
      <a href="{rel_prefix}">Home</a>
      <a href="{rel_prefix}#how-it-works">How It Works</a>
      <a href="{rel_prefix}#features">Features</a>
      <a href="{rel_prefix}blog/">Blog (All 15 Guides)</a>
      <a href="{rel_prefix}blog/vertical-jump-training/" class="mobile-sub">Vertical Jump Training</a>
      <a href="{rel_prefix}blog/vertical-jump-measurement/" class="mobile-sub">Vertical Jump Measurement</a>
      <a href="{rel_prefix}blog/dunking/" class="mobile-sub">Dunking</a>
      <a href="{rel_prefix}blog/jump-biomechanics/" class="mobile-sub">Jump Biomechanics</a>
      <a href="{rel_prefix}blog/athletic-performance/" class="mobile-sub">Athletic Performance</a>
      <a href="{rel_prefix}tools/">Free Calculators (7)</a>
      <a href="{rel_prefix}#contact">Support</a>
      <a href="{rel_prefix}#early-access" class="btn btn-primary">Get Early Access</a>
    </div>
  </header>"""


def render_footer(rel_prefix: str) -> str:
    return f"""  <footer class="footer">
    <div class="wrap">
      <a class="brand-link" href="{rel_prefix}" style="font-size: 24px;">
        <img src="{rel_prefix}assets/vertlab-logo.png" alt="VertLab logo" style="width: 38px; height: 38px;" />
        <span>Vert<em>Lab</em></span>
      </a>
      <nav aria-label="Footer">
        <a href="{rel_prefix}">Home</a>
        <a href="{rel_prefix}#how-it-works">How It Works</a>
        <a href="{rel_prefix}#features">Features</a>
        <a href="{rel_prefix}tools/">Calculators</a>
        <a href="{rel_prefix}blog/">Blog</a>
        <a href="{rel_prefix}blog/vertical-jump-training/">Training</a>
        <a href="{rel_prefix}blog/vertical-jump-measurement/">Measurement</a>
        <a href="{rel_prefix}blog/dunking/">Dunking</a>
      </nav>
      <small>© 2026 VertLab. All rights reserved.</small>
    </div>
  </footer>"""


def render_page_shell(
    *,
    title: str,
    description: str,
    canonical_path: str,
    rel_prefix: str,
    active_nav: str,
    body_html: str,
    json_ld_blocks: List[dict],
    extra_scripts: List[str] | None = None,
    og_type: str = "website",
) -> str:
    canonical_url = f"{SITE_URL}{canonical_path}"
    ld_scripts = "\n".join(
        f'  <script type="application/ld+json">\n{json.dumps(block, indent=2)}\n  </script>'
        for block in json_ld_blocks
    )
    scripts_html = "".join(
        f'  <script src="{rel_prefix}{s}?v=3" defer></script>\n'
        for s in (extra_scripts or [])
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <link rel="canonical" href="{canonical_url}" />
  <meta name="robots" content="index, follow" />
  <meta name="theme-color" content="#dc2626" />
  <meta property="og:type" content="{og_type}" />
  <meta property="og:site_name" content="VertLab" />
  <meta property="og:title" content="{html.escape(title)}" />
  <meta property="og:description" content="{html.escape(description)}" />
  <meta property="og:url" content="{canonical_url}" />
  <meta property="og:image" content="{SITE_URL}/assets/hero-athlete.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html.escape(title)}" />
  <meta name="twitter:description" content="{html.escape(description)}" />
  <link rel="icon" type="image/png" href="{rel_prefix}assets/vertlab-logo.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@1,700;1,800;1,900&family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;700&display=swap"
    rel="stylesheet"
  />
  <link rel="stylesheet" href="{rel_prefix}styles.css?v=3" />
  <link rel="stylesheet" href="{rel_prefix}assets/blog.css?v=3" />
{ld_scripts}
</head>
<body>
{render_header(rel_prefix, active_nav)}
  <main>
{body_html}
  </main>
{render_footer(rel_prefix)}
  <script src="{rel_prefix}script.js?v=3" defer></script>
{scripts_html}</body>
</html>
"""


def make_breadcrumbs(items: List[Tuple[str, str | None]], rel_prefix: str) -> Tuple[str, dict]:
    lis = []
    ld_items = []
    for pos, (label, path) in enumerate(items, 1):
        if path is not None:
            href = rel_prefix + path.lstrip("/") if path != "/" else rel_prefix
            lis.append(f'<li><a href="{href}">{html.escape(label)}</a></li>')
            ld_items.append(
                {
                    "@type": "ListItem",
                    "position": pos,
                    "name": label,
                    "item": f"{SITE_URL}{path}",
                }
            )
        else:
            lis.append(f'<li aria-current="page">{html.escape(label)}</li>')
            ld_items.append({"@type": "ListItem", "position": pos, "name": label})

    nav_html = f'<nav class="breadcrumbs" aria-label="Breadcrumb"><div class="wrap"><ol>{"".join(lis)}</ol></div></nav>'
    ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": ld_items,
    }
    return nav_html, ld


def render_tool_widget(slug: str) -> str:
    if slug == "vertical-jump-calculator":
        return """<div class="calc-grid" id="tool-vertical-jump">
          <div class="calc-panel">
            <div class="unit-toggle" role="group" aria-label="Measurement units">
              <button type="button" class="unit-btn active" data-unit="imperial">Inches</button>
              <button type="button" class="unit-btn" data-unit="metric">Centimetres</button>
            </div>
            <div class="field-group">
              <label for="vj-reach" id="vj-reach-label">Standing Reach (inches)</label>
              <input type="number" step="0.1" id="vj-reach" class="calc-input" value="94" />
              <span class="field-hint">Heels flat on the floor, dominant arm extended comfortably straight up.</span>
            </div>
            <div class="field-group">
              <label for="vj-touch" id="vj-touch-label">Max Jump Touch (inches)</label>
              <input type="number" step="0.1" id="vj-touch" class="calc-input" value="120" />
              <span class="field-hint">Highest valid mark touched with the same hand during your jump.</span>
            </div>
          </div>
          <div class="calc-result-panel" aria-live="polite">
            <span class="result-kicker">Your Vertical Jump</span>
            <div class="result-big" id="vj-res-main">26.0"</div>
            <p class="result-sub" id="vj-res-sub">66.0 cm (0.66 m)</p>
            <div class="result-metrics">
              <div class="result-mini"><small>Equivalent Airtime</small><strong id="vj-res-airtime">0.73 s</strong></div>
              <div class="result-mini"><small>Est. Takeoff Velocity</small><strong id="vj-res-vel">3.60 m/s</strong></div>
            </div>
            <div class="result-note" id="vj-res-note"></div>
          </div>
        </div>"""

    if slug == "dunk-calculator":
        return """<div class="calc-grid" id="tool-dunk">
          <div class="calc-panel">
            <div class="field-row">
              <div class="field-group">
                <label for="dunk-reach">Standing Reach (inches)</label>
                <input type="number" step="0.5" id="dunk-reach" class="calc-input" value="96" />
              </div>
              <div class="field-group">
                <label for="dunk-rim">Rim Height (feet)</label>
                <input type="number" step="0.5" id="dunk-rim" class="calc-input" value="10" />
              </div>
            </div>
            <div class="field-row">
              <div class="field-group">
                <label for="dunk-clearance">Ball Clearance (inches)</label>
                <input type="number" step="0.5" id="dunk-clearance" class="calc-input" value="6" />
                <span class="field-hint">Typically 5"–7" depending on hand size &amp; finish.</span>
              </div>
              <div class="field-group">
                <label for="dunk-current">Current Vertical (inches)</label>
                <input type="number" step="0.5" id="dunk-current" class="calc-input" value="25" />
                <span class="field-hint">Use your running approach jump if dunking off a run-up.</span>
              </div>
            </div>
          </div>
          <div class="calc-result-panel" aria-live="polite">
            <span class="result-kicker">Required Vertical to Dunk</span>
            <div class="result-big" id="dunk-res-req">30.0"</div>
            <p class="result-sub" id="dunk-res-sub"></p>
            <div class="result-metrics">
              <div class="result-mini"><small>Vertical to Touch Rim</small><strong id="dunk-res-rim">24.0"</strong></div>
              <div class="result-mini"><small>Gap From Current Jump</small><strong id="dunk-res-gap">5.0" to go</strong></div>
            </div>
            <div class="result-note" id="dunk-res-note"></div>
          </div>
        </div>"""

    if slug == "airtime-calculator":
        return """<div class="calc-grid" id="tool-airtime">
          <div class="calc-panel">
            <div class="unit-toggle" role="group" aria-label="Input mode">
              <button type="button" class="unit-btn active" data-air-mode="seconds">Flight Time (s)</button>
              <button type="button" class="unit-btn" data-air-mode="frames">Video Frames + FPS</button>
            </div>
            <div id="air-sec-group">
              <div class="field-group">
                <label for="air-seconds">Flight Time / Airtime (seconds)</label>
                <input type="number" step="0.01" id="air-seconds" class="calc-input" value="0.72" />
                <span class="field-hint">Time elapsed from last toe-off frame to first landing contact frame.</span>
              </div>
            </div>
            <div id="air-frame-group" style="display:none;">
              <div class="field-row">
                <div class="field-group">
                  <label for="air-frames">Frames Airborne</label>
                  <input type="number" step="1" id="air-frames" class="calc-input" value="86" />
                </div>
                <div class="field-group">
                  <label for="air-fps">Original Video FPS</label>
                  <select id="air-fps" class="calc-select">
                    <option value="60">60 FPS</option>
                    <option value="120" selected>120 FPS</option>
                    <option value="240">240 FPS</option>
                  </select>
                </div>
              </div>
            </div>
          </div>
          <div class="calc-result-panel" aria-live="polite">
            <span class="result-kicker">Estimated Jump Height</span>
            <div class="result-big" id="air-res-in">25.0"</div>
            <p class="result-sub" id="air-res-cm">63.5 cm (0.635 m)</p>
            <div class="result-metrics">
              <div class="result-mini"><small>Measured Flight Time</small><strong id="air-res-time">0.720 s</strong></div>
              <div class="result-mini"><small>Takeoff Velocity</small><strong id="air-res-vel">3.53 m/s</strong></div>
            </div>
            <div class="result-note" id="air-res-note"></div>
          </div>
        </div>"""

    if slug == "vertical-jump-percentile-calculator":
        return """<div class="calc-grid" id="tool-percentile">
          <div class="calc-panel">
            <div class="field-group">
              <label for="pct-cohort">Reference Cohort (Standing Vertical)</label>
              <select id="pct-cohort" class="calc-select">
                <option value="adult_male_rec">Recreationally Active Adult Men</option>
                <option value="adult_female_rec">Recreationally Active Adult Women</option>
                <option value="hs_basketball_m">Competitive High School Boys Basketball</option>
                <option value="hs_basketball_f">Competitive High School Girls Basketball / Volleyball</option>
                <option value="college_court_m">Collegiate Men Court Athletes</option>
                <option value="college_court_f">Collegiate Women Court Athletes</option>
              </select>
            </div>
            <div class="field-row">
              <div class="field-group">
                <label for="pct-height">Your Standing Vertical</label>
                <input type="number" step="0.5" id="pct-height" class="calc-input" value="24" />
              </div>
              <div class="field-group">
                <label for="pct-unit">Unit</label>
                <select id="pct-unit" class="calc-select">
                  <option value="in" selected>Inches</option>
                  <option value="cm">Centimetres</option>
                </select>
              </div>
            </div>
          </div>
          <div class="calc-result-panel" aria-live="polite">
            <span class="result-kicker">Estimated Cohort Rank</span>
            <div class="result-big" id="pct-res-val">81st Percentile</div>
            <p class="result-sub" id="pct-res-sub"></p>
            <div class="result-metrics">
              <div class="result-mini"><small>Cohort Midpoint</small><strong id="pct-res-avg">20.5"</strong></div>
              <div class="result-mini"><small>Difference</small><strong id="pct-res-diff">+3.5"</strong></div>
            </div>
            <div class="result-note" id="pct-res-note"></div>
          </div>
        </div>"""

    if slug == "standing-reach-calculator":
        return """<div class="calc-grid" id="tool-standing-reach">
          <div class="calc-panel">
            <div class="field-row">
              <div class="field-group">
                <label for="sr-feet">Height (feet)</label>
                <input type="number" step="1" min="4" max="7" id="sr-feet" class="calc-input" value="6" />
              </div>
              <div class="field-group">
                <label for="sr-inches">Height (inches)</label>
                <input type="number" step="0.5" min="0" max="11.5" id="sr-inches" class="calc-input" value="0" />
              </div>
            </div>
            <div class="field-group">
              <label for="sr-wingspan">Wingspan in inches (optional)</label>
              <input type="number" step="0.5" id="sr-wingspan" class="calc-input" placeholder="e.g. 74 (leave blank to estimate from height)" />
              <span class="field-hint">Including wingspan narrows the uncertainty band, but direct wall measurement is always best.</span>
            </div>
          </div>
          <div class="calc-result-panel" aria-live="polite">
            <span class="result-kicker">Estimated Standing Reach</span>
            <div class="result-big" id="sr-res-main">94.7"</div>
            <p class="result-sub" id="sr-res-sub">7' 10.7" · 240.5 cm</p>
            <div class="result-metrics">
              <div class="result-mini"><small>Expected Range</small><strong id="sr-res-range">92.2" – 97.2"</strong></div>
              <div class="result-mini"><small>Est. Rim Touch Jump</small><strong id="sr-res-rim">25.3"</strong></div>
            </div>
            <div class="result-note" id="sr-res-note"></div>
          </div>
        </div>"""

    if slug == "vertical-jump-program-generator":
        return """<div class="calc-grid" id="tool-program-gen">
          <div class="calc-panel">
            <div class="field-group">
              <label for="pg-exp">Training Experience</label>
              <select id="pg-exp" class="calc-select">
                <option value="beginner">Beginner (&lt; 6 months lifting / jumping)</option>
                <option value="intermediate" selected>Intermediate (consistent lifting &amp; sport)</option>
                <option value="advanced">Advanced (strong base &amp; plyometric experience)</option>
              </select>
            </div>
            <div class="field-group">
              <label for="pg-equip">Available Equipment</label>
              <select id="pg-equip" class="calc-select">
                <option value="full_gym" selected>Full Gym (barbell, trap bar, boxes)</option>
                <option value="home_weights">Home Weights (dumbbells / kettlebells)</option>
                <option value="bodyweight">Bodyweight Only</option>
              </select>
            </div>
            <div class="field-row">
              <div class="field-group">
                <label for="pg-goal">Primary Goal</label>
                <select id="pg-goal" class="calc-select">
                  <option value="dunking" selected>Running Vertical &amp; Dunking</option>
                  <option value="standing">Standing Vertical Jump</option>
                  <option value="athletic">All-Around Explosive Power</option>
                </select>
              </div>
              <div class="field-group">
                <label for="pg-days">Jump + Lift Days / Week</label>
                <select id="pg-days" class="calc-select">
                  <option value="2" selected>2 Days / Week (In-Season / Balanced)</option>
                  <option value="3">3 Days / Week (Off-Season)</option>
                </select>
              </div>
            </div>
          </div>
          <div class="calc-result-panel" aria-live="polite">
            <span class="result-kicker">Your Sample Weekly Plan</span>
            <p class="result-sub" id="pg-summary" style="margin-top:6px;">2 sessions/week · Intermediate · full gym</p>
            <div class="program-output" id="pg-output"></div>
          </div>
        </div>"""

    if slug == "jump-power-calculator":
        return """<div class="calc-grid" id="tool-jump-power">
          <div class="calc-panel">
            <div class="unit-toggle" role="group" aria-label="Units">
              <button type="button" class="unit-btn active" data-unit="imperial">Inches &amp; lbs</button>
              <button type="button" class="unit-btn" data-unit="metric">cm &amp; kg</button>
            </div>
            <div class="field-group">
              <label for="jp-height" id="jp-height-label">Jump Height (inches)</label>
              <input type="number" step="0.5" id="jp-height" class="calc-input" value="28" />
            </div>
            <div class="field-group">
              <label for="jp-weight" id="jp-weight-label">Body Weight (lbs)</label>
              <input type="number" step="1" id="jp-weight" class="calc-input" value="180" />
            </div>
          </div>
          <div class="calc-result-panel" aria-live="polite">
            <span class="result-kicker">Estimated Peak Power (Sayers 1999)</span>
            <div class="result-big" id="jp-res-sayers">5,960 W</div>
            <p class="result-sub" id="jp-res-rel">73.0 W/kg relative peak power</p>
            <div class="result-metrics">
              <div class="result-mini"><small>Harman Peak Power</small><strong id="jp-res-harman-peak">9,163 W</strong></div>
              <div class="result-mini"><small>Harman Average Power</small><strong id="jp-res-harman-avg">1,992 W</strong></div>
            </div>
            <div class="result-note">
              Estimates derived from Sayers et al. (1999) and Harman et al. (1991). Regression formulas approximate power from height and mass rather than measuring direct force-plate power.
            </div>
          </div>
        </div>"""

    return ""


def build() -> None:
    pillars = json.loads((CONTENT_DIR / "pillars.json").read_text())
    pillar_map = {p["id"]: p for p in pillars}
    tools = json.loads((CONTENT_DIR / "tools_data.json").read_text())
    tool_map = {t["slug"]: t for t in tools}

    # Load all articles
    articles = []
    for md_path in sorted(ARTICLES_DIR.glob("*.md")):
        meta, body = parse_frontmatter(md_path.read_text())
        slug = meta["slug"]
        pillar_id = meta["pillar"]
        pillar = pillar_map[pillar_id]
        words = len(body.split())
        read_mins = max(3, math.ceil(words / 220))
        articles.append(
            {
                "title": meta["title"],
                "description": meta["description"],
                "slug": slug,
                "pillar": pillar_id,
                "isCornerstone": bool(meta.get("isCornerstone", slug == pillar["cornerstoneSlug"])),
                "publishedDate": meta.get("publishedDate", PUBLISH_DATE),
                "updatedDate": meta.get("updatedDate", PUBLISH_DATE),
                "author": meta.get("author", "VertLab Performance Team"),
                "readMins": read_mins,
                "words": words,
                "urlPath": f"/blog/{pillar_id}/{slug}/",
                "body": body,
            }
        )

    article_by_path = {a["urlPath"]: a for a in articles}
    sitemap_urls: List[Tuple[str, str]] = [("/", "1.0")]

    # 1. Build all 15 Article Pages
    for art in articles:
        pillar = pillar_map[art["pillar"]]
        rel_prefix = "../../../"
        body_html, toc, refs = markdown_to_html(art["body"], rel_prefix)
        bc_html, bc_ld = make_breadcrumbs(
            [
                ("Home", "/"),
                ("Blog", "/blog/"),
                (pillar["name"], f"/blog/{pillar['id']}/"),
                (art["title"], None),
            ],
            rel_prefix,
        )

        # Build sidebar TOC
        toc_items = "".join(f'<li><a href="#{hid}">{html.escape(htext)}</a></li>' for hid, htext in toc)
        # Pillar sibling articles + cornerstone
        same_pillar = [a for a in articles if a["pillar"] == art["pillar"] and a["slug"] != art["slug"]]
        cross_pillar = [
            a
            for a in articles
            if a["pillar"] != art["pillar"] and a["isCornerstone"]
        ][:2]
        related_cards = "".join(
            f"""<a href="{rel_prefix}{r['urlPath'].lstrip('/')}" class="article-card">
              <div>
                <span class="card-badge">{html.escape(pillar_map[r['pillar']]['shortName'])}</span>
                <h3>{html.escape(r['title'])}</h3>
                <p>{html.escape(r['description'])}</p>
              </div>
              <div class="card-foot"><span>{r['readMins']} min read</span><span class="read-more">Read guide →</span></div>
            </a>"""
            for r in (same_pillar + cross_pillar)[:3]
        )

        # Related calculators for this pillar
        tool_links_html = "".join(
            f'<li><a href="{rel_prefix}tools/{tslug}/">{html.escape(tool_map[tslug]["name"])}</a></li>'
            for tslug in pillar.get("featuredTools", [])
            if tslug in tool_map
        )

        # References HTML
        refs_html = ""
        if refs:
            ref_lis = []
            for rurl in refs:
                citation = VERIFIED_REFS.get(rurl, rurl)
                ref_lis.append(
                    f'<li>{html.escape(citation)} <a href="{rurl}" target="_blank" rel="noopener noreferrer">View study</a></li>'
                )
            refs_html = f"""<section style="margin-top:36px;padding-top:24px;border-top:1px solid var(--line);">
              <h2 id="references" style="margin-top:0;">Research References</h2>
              <ol class="references-list">{"".join(ref_lis)}</ol>
            </section>"""

        badge_text = "Cornerstone Guide" if art["isCornerstone"] else pillar["name"]
        article_body = f"""{bc_html}
    <article class="article-shell">
      <div class="wrap">
        <div class="article-layout">
          <div>
            <header class="article-header">
              <span class="kicker"><span class="slashes"><i></i><i></i></span>{html.escape(badge_text)}</span>
              <h1>{html.escape(art['title'])}</h1>
              <p class="lead" style="max-width:none;">{html.escape(art['description'])}</p>
              <div class="article-meta">
                <span>By <strong>{html.escape(art['author'])}</strong></span>
                <span>•</span>
                <span>Published <time datetime="{art['publishedDate']}">{PUBLISH_DATE_HUMAN}</time></span>
                <span>•</span>
                <span>Updated <time datetime="{art['updatedDate']}">{PUBLISH_DATE_HUMAN}</time></span>
                <span>•</span>
                <span>{art['readMins']} min read</span>
              </div>
            </header>

            <div class="prose">
              {body_html}

              <div class="article-cta">
                <div>
                  <span class="kicker" style="color:#fff;"><span class="slashes white"><i></i><i></i></span>Measure. Train. Elevate.</span>
                  <h3>{html.escape(pillar['ctaHeadline'])}</h3>
                  <p>{html.escape(pillar['ctaCopy'])}</p>
                </div>
                <a href="{rel_prefix}#early-access" class="btn btn-white">{html.escape(pillar['ctaButton'])} →</a>
              </div>

              {refs_html}
            </div>
          </div>

          <aside class="article-sidebar">
            <div class="side-card">
              <h4>On This Page</h4>
              <ul class="toc-list">{toc_items}</ul>
            </div>
            <div class="side-card">
              <h4>Free Calculators</h4>
              <ul class="toc-list">{tool_links_html}<li><a href="{rel_prefix}tools/">View all 7 free tools →</a></li></ul>
            </div>
            <div class="side-card">
              <h4>Pillar Hub</h4>
              <p style="margin:0 0 12px;font-size:13.5px;color:var(--ink-2);">{html.escape(pillar['intro'])}</p>
              <a href="{rel_prefix}blog/{pillar['id']}/" class="btn btn-ghost" style="width:100%;">Explore {html.escape(pillar['shortName'])} →</a>
            </div>
          </aside>
        </div>

        <section style="margin-top:64px;padding-top:40px;border-top:1px solid var(--line);">
          <div class="pillar-head" style="margin-bottom:22px;">
            <div>
              <span class="kicker"><span class="slashes"><i></i><i></i></span>Keep Reading</span>
              <h2 class="poster h3" style="margin-top:8px;">Related Guides</h2>
            </div>
            <a href="{rel_prefix}blog/" class="btn btn-ghost">All Blog Pillars</a>
          </div>
          <div class="article-grid">{related_cards}</div>
        </section>
      </div>
    </article>"""

        article_ld = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": art["title"],
            "description": art["description"],
            "datePublished": art["publishedDate"],
            "dateModified": art["updatedDate"],
            "author": {"@type": "Organization", "name": art["author"], "url": SITE_URL},
            "publisher": {
                "@type": "Organization",
                "name": "VertLab",
                "url": SITE_URL,
                "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/vertlab-logo.png"},
            },
            "mainEntityOfPage": {"@type": "WebPage", "@id": f"{SITE_URL}{art['urlPath']}"},
        }

        out_file = ROOT / "blog" / art["pillar"] / art["slug"] / "index.html"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(
            render_page_shell(
                title=f"{art['title']} | VertLab",
                description=art["description"],
                canonical_path=art["urlPath"],
                rel_prefix=rel_prefix,
                active_nav="blog",
                body_html=article_body,
                json_ld_blocks=[article_ld, bc_ld],
                og_type="article",
            )
        )
        sitemap_urls.append((art["urlPath"], "0.85" if art["isCornerstone"] else "0.75"))

    # 2. Build 5 Pillar Landing Pages
    for pillar in pillars:
        rel_prefix = "../../"
        p_articles = [a for a in articles if a["pillar"] == pillar["id"]]
        p_articles.sort(key=lambda a: (0 if a["isCornerstone"] else 1, a["slug"]))
        bc_html, bc_ld = make_breadcrumbs(
            [("Home", "/"), ("Blog", "/blog/"), (pillar["name"], None)],
            rel_prefix,
        )

        cards_html = "".join(
            f"""<a href="{rel_prefix}{a['urlPath'].lstrip('/')}" class="article-card{' cornerstone' if a['isCornerstone'] else ''}">
              <div>
                <span class="card-badge{' solid' if a['isCornerstone'] else ''}">{'Cornerstone Guide' if a['isCornerstone'] else 'Guide'}</span>
                <h3>{html.escape(a['title'])}</h3>
                <p>{html.escape(a['description'])}</p>
              </div>
              <div class="card-foot"><span>{a['readMins']} min read</span><span class="read-more">Read article →</span></div>
            </a>"""
            for a in p_articles
        )

        other_pillars = "".join(
            f'<a href="{rel_prefix}blog/{p["id"]}/" class="pillar-pill{" active" if p["id"] == pillar["id"] else ""}">{html.escape(p["name"])}</a>'
            for p in pillars
        )

        pillar_tools = "".join(
            f"""<a href="{rel_prefix}tools/{ts}/" class="tool-hub-card">
              <div>
                <span class="card-badge">{html.escape(tool_map[ts]['badge'])}</span>
                <h3>{html.escape(tool_map[ts]['name'])}</h3>
                <p>{html.escape(tool_map[ts]['shortDesc'])}</p>
              </div>
              <div class="card-foot"><span>Free interactive tool</span><span class="read-more">Open tool →</span></div>
            </a>"""
            for ts in pillar.get("featuredTools", [])
            if ts in tool_map
        )

        pillar_body = f"""{bc_html}
    <section class="hub-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>Content Pillar</span>
        <h1 class="poster h1">{html.escape(pillar['name'])}</h1>
        <p class="lead" style="max-width:680px;">{html.escape(pillar['intro'])}</p>
        <div class="pillar-pills">{other_pillars}</div>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap">
        <div class="article-grid">{cards_html}</div>

        <div style="margin-top:52px;">
          <span class="kicker"><span class="slashes"><i></i><i></i></span>Recommended Tools</span>
          <h2 class="poster h3" style="margin:8px 0 18px;">Free Calculators for {html.escape(pillar['shortName'])}</h2>
          <div class="tools-hub-grid" style="margin-top:0;">{pillar_tools}</div>
        </div>

        <div class="article-cta" style="margin-top:52px;">
          <div>
            <span class="kicker" style="color:#fff;"><span class="slashes white"><i></i><i></i></span>Measure. Train. Elevate.</span>
            <h3>{html.escape(pillar['ctaHeadline'])}</h3>
            <p>{html.escape(pillar['ctaCopy'])}</p>
          </div>
          <a href="{rel_prefix}#early-access" class="btn btn-white">{html.escape(pillar['ctaButton'])} →</a>
        </div>
      </div>
    </section>"""

        out_file = ROOT / "blog" / pillar["id"] / "index.html"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(
            render_page_shell(
                title=pillar["seoTitle"],
                description=pillar["description"],
                canonical_path=f"/blog/{pillar['id']}/",
                rel_prefix=rel_prefix,
                active_nav="blog",
                body_html=pillar_body,
                json_ld_blocks=[bc_ld],
            )
        )
        sitemap_urls.append((f"/blog/{pillar['id']}/", "0.85"))

    # 3. Build Central Blog Hub (/blog/index.html)
    rel_prefix = "../"
    bc_html, bc_ld = make_breadcrumbs([("Home", "/"), ("Blog", None)], rel_prefix)
    hub_pills = "".join(
        f'<a href="#pillar-{p["id"]}" class="pillar-pill">{html.escape(p["name"])}</a>'
        for p in pillars
    )
    pillar_sections_html = []
    for p in pillars:
        p_arts = [a for a in articles if a["pillar"] == p["id"]]
        p_arts.sort(key=lambda a: (0 if a["isCornerstone"] else 1, a["slug"]))
        cards = "".join(
            f"""<a href="{rel_prefix}{a['urlPath'].lstrip('/')}" class="article-card{' cornerstone' if a['isCornerstone'] else ''}">
              <div>
                <span class="card-badge{' solid' if a['isCornerstone'] else ''}">{'Cornerstone Guide' if a['isCornerstone'] else 'Guide'}</span>
                <h3>{html.escape(a['title'])}</h3>
                <p>{html.escape(a['description'])}</p>
              </div>
              <div class="card-foot"><span>{a['readMins']} min read</span><span class="read-more">Read article →</span></div>
            </a>"""
            for a in p_arts
        )
        pillar_sections_html.append(
            f"""<section class="pillar-section" id="pillar-{p['id']}">
              <div class="wrap">
                <div class="pillar-head">
                  <div>
                    <span class="kicker"><span class="slashes"><i></i><i></i></span>Pillar</span>
                    <h2 class="poster h2" style="margin-top:8px;">{html.escape(p['name'])}</h2>
                    <p>{html.escape(p['intro'])}</p>
                  </div>
                  <a href="./{p['id']}/" class="btn btn-ghost">Explore Pillar →</a>
                </div>
                <div class="article-grid">{cards}</div>
              </div>
            </section>"""
        )

    blog_hub_body = f"""{bc_html}
    <section class="hub-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>VertLab Knowledge Hub</span>
        <h1 class="poster h1">Vertical Jump Training, <span class="red-text">Measurement &amp; Science</span></h1>
        <p class="lead" style="max-width:680px;">Evidence-based guides on vertical jump testing, biomechanics, dunking, strength and plyometric programming, and athletic power—built to help you measure, train, and elevate.</p>
        <div class="pillar-pills">
          {hub_pills}
          <a href="{rel_prefix}tools/" class="pillar-pill active">Free Calculators (7) →</a>
        </div>
      </div>
    </section>
    {"".join(pillar_sections_html)}"""

    (ROOT / "blog" / "index.html").write_text(
        render_page_shell(
            title="VertLab Blog — Vertical Jump Training, Measurement, Dunking & Biomechanics",
            description="Explore 15 authoritative vertical jump guides across training, accurate measurement, dunking, biomechanics, and explosive athletic performance.",
            canonical_path="/blog/",
            rel_prefix=rel_prefix,
            active_nav="blog",
            body_html=blog_hub_body,
            json_ld_blocks=[bc_ld],
        )
    )
    sitemap_urls.append(("/blog/", "0.90"))

    # 4. Build All 7 Interactive SEO Tool Pages (/tools/<slug>/index.html)
    for tool in tools:
        rel_prefix = "../../"
        bc_html, bc_ld = make_breadcrumbs(
            [("Home", "/"), ("Tools", "/tools/"), (tool["name"], None)],
            rel_prefix,
        )
        widget_html = render_tool_widget(tool["slug"])
        faqs_html = "".join(
            f'<details class="faq-item"><summary>{html.escape(f["q"])}</summary><p>{html.escape(f["a"])}</p></details>'
            for f in tool["faqs"]
        )
        rel_art_cards = "".join(
            f"""<a href="{rel_prefix}{ap.lstrip('/')}" class="article-card">
              <div>
                <span class="card-badge">{html.escape(pillar_map[article_by_path[ap]['pillar']]['shortName'])}</span>
                <h3>{html.escape(article_by_path[ap]['title'])}</h3>
                <p>{html.escape(article_by_path[ap]['description'])}</p>
              </div>
              <div class="card-foot"><span>{article_by_path[ap]['readMins']} min read</span><span class="read-more">Read guide →</span></div>
            </a>"""
            for ap in tool["relatedArticles"]
            if ap in article_by_path
        )

        other_tools = "".join(
            f'<a href="{rel_prefix}tools/{t["slug"]}/" class="pillar-pill{" active" if t["slug"] == tool["slug"] else ""}">{html.escape(t["name"])}</a>'
            for t in tools
        )

        tool_body = f"""{bc_html}
    <section class="hub-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>{html.escape(tool['badge'])}</span>
        <h1 class="poster h1">{html.escape(tool['name'])}</h1>
        <p class="lead" style="max-width:680px;">{html.escape(tool['description'])}</p>
      </div>
    </section>

    <section class="section-tight">
      <div class="wrap">
        {widget_html}

        <div class="prose" style="max-width:840px;margin-top:16px;">
          <h2>Formula &amp; Method</h2>
          <p><code>{html.escape(tool['formula'])}</code></p>
          <h2>Important Limitations</h2>
          <p>{html.escape(tool['limitations'])}</p>

          <h2>Frequently Asked Questions</h2>
          <div class="faq-list">{faqs_html}</div>
        </div>

        <div class="article-cta" style="margin-top:44px;">
          <div>
            <span class="kicker" style="color:#fff;"><span class="slashes white"><i></i><i></i></span>Measure. Train. Elevate.</span>
            <h3>Measure your jump automatically with VertLab.</h3>
            <p>Turn your phone into a personal vertical jump coach—measure your vertical, analyze technique, and get personalized training.</p>
          </div>
          <a href="{rel_prefix}#early-access" class="btn btn-white">Join Early Access →</a>
        </div>

        <section style="margin-top:52px;">
          <span class="kicker"><span class="slashes"><i></i><i></i></span>Related Reading</span>
          <h2 class="poster h3" style="margin:8px 0 20px;">Guides Behind This Calculator</h2>
          <div class="article-grid">{rel_art_cards}</div>
        </section>

        <section style="margin-top:46px;">
          <span class="kicker"><span class="slashes"><i></i><i></i></span>More Free Tools</span>
          <div class="pillar-pills">{other_tools}</div>
        </section>
      </div>
    </section>"""

        app_ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": f"VertLab {tool['name']}",
            "url": f"{SITE_URL}/tools/{tool['slug']}/",
            "applicationCategory": "SportsApplication",
            "operatingSystem": "All",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "description": tool["description"],
        }
        faq_ld = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f["q"],
                    "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                }
                for f in tool["faqs"]
            ],
        }

        out_file = ROOT / "tools" / tool["slug"] / "index.html"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(
            render_page_shell(
                title=tool["seoTitle"],
                description=tool["description"],
                canonical_path=f"/tools/{tool['slug']}/",
                rel_prefix=rel_prefix,
                active_nav="tools",
                body_html=tool_body,
                json_ld_blocks=[app_ld, faq_ld, bc_ld],
                extra_scripts=["assets/tools.js"],
            )
        )
        sitemap_urls.append((f"/tools/{tool['slug']}/", "0.85"))

    # 5. Build Tools Hub (/tools/index.html)
    rel_prefix = "../"
    bc_html, bc_ld = make_breadcrumbs([("Home", "/"), ("Tools", None)], rel_prefix)
    tools_cards = "".join(
        f"""<a href="./{t['slug']}/" class="tool-hub-card">
          <div>
            <span class="card-badge">{html.escape(t['badge'])}</span>
            <h2>{html.escape(t['name'])}</h2>
            <p>{html.escape(t['shortDesc'])}</p>
          </div>
          <div class="card-foot"><span>Free Calculator</span><span class="read-more">Launch tool →</span></div>
        </a>"""
        for t in tools
    )
    tools_hub_body = f"""{bc_html}
    <section class="hub-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>Free Vertical Jump Tools</span>
        <h1 class="poster h1">Calculators &amp; <span class="red-text">Jump Tools</span></h1>
        <p class="lead" style="max-width:680px;">Measure your vertical jump, calculate the height needed to dunk, convert airtime into inches, estimate jump power, and build a structured weekly workout plan.</p>
      </div>
    </section>
    <section class="section-tight">
      <div class="wrap">
        <div class="tools-hub-grid" style="margin-top:0;">{tools_cards}</div>
        <div class="article-cta" style="margin-top:52px;">
          <div>
            <span class="kicker" style="color:#fff;"><span class="slashes white"><i></i><i></i></span>Measure. Train. Elevate.</span>
            <h3>Go beyond calculators with VertLab.</h3>
            <p>Measure jumps from video, discover what's holding back your technique, and train with a personalized plan on iOS &amp; Android.</p>
          </div>
          <a href="{rel_prefix}#early-access" class="btn btn-white">Join Early Access →</a>
        </div>
      </div>
    </section>"""

    (ROOT / "tools" / "index.html").write_text(
        render_page_shell(
            title="Free Vertical Jump Calculators & Tools | VertLab",
            description="7 free interactive vertical jump calculators: vertical jump height, dunk calculator, airtime converter, percentile benchmarks, standing reach, jump power, and workout generator.",
            canonical_path="/tools/",
            rel_prefix=rel_prefix,
            active_nav="tools",
            body_html=tools_hub_body,
            json_ld_blocks=[bc_ld],
        )
    )
    sitemap_urls.append(("/tools/", "0.90"))

    # 6. Write sitemap.xml & robots.txt
    url_entries = "\n".join(
        f"""  <url>
    <loc>{SITE_URL}{path}</loc>
    <lastmod>{PUBLISH_DATE}</lastmod>
    <priority>{prio}</priority>
  </url>"""
        for path, prio in sitemap_urls
    )
    (ROOT / "sitemap.xml").write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_entries}
</urlset>
"""
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
    )

    print(
        f"Built VertLab SEO site: {len(articles)} articles, {len(pillars)} pillar hubs, "
        f"{len(tools)} interactive tools, /blog/, /tools/, sitemap.xml ({len(sitemap_urls)} URLs), robots.txt"
    )


if __name__ == "__main__":
    build()
