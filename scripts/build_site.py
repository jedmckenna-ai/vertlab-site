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
PUBLISH_DATE = "2026-12-04"
PUBLISH_DATE_HUMAN = "December 4, 2026"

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
          <li class="nav-item"><a href="{rel_prefix}support/" class="{cls('support')}">Support</a></li>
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
      <a href="{rel_prefix}support/">Support</a>
      <a href="{rel_prefix}#early-access" class="btn btn-primary">Get Early Access</a>
    </div>
  </header>"""


def render_footer(rel_prefix: str) -> str:
    return f"""  <footer class="footer">
    <div class="wrap">
      <div class="footer-grid">
        <div class="footer-brand-col">
          <a class="brand-link" href="{rel_prefix}" style="font-size: 24px;">
            <img src="{rel_prefix}assets/vertlab-logo.png" alt="VertLab logo" width="38" height="38" style="width: 38px; height: 38px;" />
            <span>Vert<em>Lab</em></span>
          </a>
          <p class="footer-tagline">
            Measure your vertical, refine your technique, and train smarter on iOS and Android.
          </p>
          <div class="store-badges is-coming-soon footer-badges">
            <a href="{rel_prefix}#early-access" class="store-badge" tabindex="-1" aria-hidden="true">
              <svg width="16" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                <path d="M16.37 12.6c-.02-2.3 1.88-3.4 1.96-3.46-1.07-1.56-2.73-1.78-3.32-1.8-1.41-.14-2.76.83-3.48.83-.72 0-1.82-.81-3-.79-1.54.02-2.96.9-3.76 2.27-1.6 2.78-.41 6.9 1.15 9.15.76 1.1 1.67 2.34 2.86 2.3 1.15-.05 1.58-.74 2.97-.74 1.38 0 1.77.74 2.98.72 1.24-.02 2.02-1.12 2.77-2.23.87-1.28 1.23-2.52 1.25-2.58-.03-.01-2.4-.92-2.42-3.66zM14.1 5.86c.63-.77 1.06-1.83.94-2.89-.91.04-2.02.61-2.67 1.37-.58.67-1.1 1.76-.96 2.8 1.02.08 2.06-.52 2.69-1.28z"/>
              </svg>
              <span class="store-badge-text">
                <span class="store-badge-kicker">Download on the</span>
                <span class="store-badge-title">App Store</span>
              </span>
            </a>
            <a href="{rel_prefix}#early-access" class="store-badge light" tabindex="-1" aria-hidden="true">
              <svg width="15" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M3.61 1.814L13.793 12 3.61 22.186a1.5 1.5 0 01-.61-1.21V3.024c0-.5.246-.95.61-1.21z" fill="#4285F4"/>
                <path d="M17.207 8.586L13.793 12l3.414 3.414 3.857-2.204a1.4 1.4 0 000-2.42l-3.857-2.204z" fill="#FBBC04"/>
                <path d="M3.61 22.186L13.793 12l3.414 3.414-12.39 7.08a1.48 1.48 0 01-1.207-.308z" fill="#EA4335"/>
                <path d="M3.61 1.814a1.48 1.48 0 011.207-.308l12.39 7.08L13.793 12 3.61 1.814z" fill="#34A853"/>
              </svg>
              <span class="store-badge-text">
                <span class="store-badge-kicker">Get it on</span>
                <span class="store-badge-title">Google Play</span>
              </span>
            </a>
            <a href="{rel_prefix}#early-access" class="coming-soon-cover" aria-label="Coming soon on iOS and Android">
              <span class="coming-soon-pill">Coming Soon</span>
            </a>
          </div>
        </div>

        <div>
          <h3 class="footer-col-heading">Training &amp; Guides</h3>
          <ul class="footer-links">
            <li><a href="{rel_prefix}blog/vertical-jump-training/how-to-increase-vertical-jump/">How to Increase Your Vertical</a></li>
            <li><a href="{rel_prefix}blog/vertical-jump-training/best-vertical-jump-exercises/">10 Best Jump Exercises</a></li>
            <li><a href="{rel_prefix}blog/vertical-jump-training/12-week-vertical-jump-program/">12-Week Jump Program</a></li>
            <li><a href="{rel_prefix}blog/dunking/how-to-dunk-a-basketball/">How to Dunk a Basketball</a></li>
            <li><a href="{rel_prefix}blog/jump-biomechanics/science-of-vertical-jumping/">Science of Vertical Jumping</a></li>
            <li><a href="{rel_prefix}blog/vertical-jump-measurement/measure-vertical-jump-with-phone/">Measure With Your Phone</a></li>
          </ul>
        </div>

        <div>
          <h3 class="footer-col-heading">Calculators &amp; Tools</h3>
          <ul class="footer-links">
            <li><a href="{rel_prefix}tools/vertical-jump-calculator/">Vertical Jump Calculator</a></li>
            <li><a href="{rel_prefix}tools/dunk-calculator/">Dunk Calculator</a></li>
            <li><a href="{rel_prefix}tools/airtime-calculator/">Airtime Calculator</a></li>
            <li><a href="{rel_prefix}tools/vertical-jump-percentile-calculator/">Vertical Jump Percentiles</a></li>
            <li><a href="{rel_prefix}tools/standing-reach-calculator/">Standing Reach Calculator</a></li>
            <li><a href="{rel_prefix}tools/vertical-jump-program-generator/">Jump Program Generator</a></li>
          </ul>
        </div>

        <div>
          <h3 class="footer-col-heading">Company &amp; Legal</h3>
          <ul class="footer-links">
            <li><a href="{rel_prefix}support/">Support &amp; Contact</a></li>
            <li><a href="{rel_prefix}privacy/">Privacy Policy</a></li>
            <li><a href="{rel_prefix}terms/">Terms of Use</a></li>
            <li><a href="{rel_prefix}delete-account/">Delete Account</a></li>
            <li><a href="{rel_prefix}support/#faq">FAQ</a></li>
          </ul>
        </div>
      </div>

      <div class="footer-bottom">
        <small>© 2026 VertLab. All rights reserved.</small>
        <span>Vertical jump measurement &amp; training for iOS and Android.</span>
      </div>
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
        f'  <script src="{rel_prefix}{s}?v=4" defer></script>\n'
        for s in (extra_scripts or [])
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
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
  <link rel="stylesheet" href="{rel_prefix}styles.css?v=4" />
  <link rel="stylesheet" href="{rel_prefix}assets/blog.css?v=4" />
{ld_scripts}
  <script defer src="/analytics.js?v=2"></script>
</head>
<body>
{render_header(rel_prefix, active_nav)}
  <main>
{body_html}
  </main>
{render_footer(rel_prefix)}
  <script src="{rel_prefix}script.js?v=5" defer></script>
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

    # 6. Build Legal & Support Pages (/privacy/, /support/, /terms/, /delete-account/)
    rel_prefix = "../"

    # 6a. Privacy Policy (/privacy/index.html)
    bc_html, bc_ld = make_breadcrumbs([("Home", "/"), ("Privacy Policy", None)], rel_prefix)
    privacy_body = f"""{bc_html}
    <section class="page-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>Legal &amp; Privacy</span>
        <h1 class="poster h1">VertLab Privacy Policy</h1>
        <p class="page-meta">Effective December 16, 2026 · Operated by Orious · Contact: <a href="mailto:support@vertlab.app" style="color:var(--red);">support@vertlab.app</a></p>
      </div>
    </section>
    <section>
      <div class="wrap">
        <div class="legal-body">
          <div class="legal-callout">
            <strong>Privacy at a glance:</strong> Your full raw jump videos stay on your device by default. Before VertLab sends extracted still frames or performance metrics to Google (Gemini API) for jump frame detection or OpenAI for technique &amp; LeCoach coaching reports, we ask for your <strong>explicit consent</strong>—and you can revoke consent anytime in <strong>Profile → Settings → AI Data &amp; Privacy</strong>. VertLab never sells personal data and contains no ads.
          </div>

          <h2>1. Information Used by VertLab</h2>
          <p>VertLab measures vertical jumps, builds personalized training programs, and generates LeCoach coaching reports. Depending on the features you choose to use, VertLab stores or processes:</p>
          <ul>
            <li><strong>Local profile &amp; preferences:</strong> Age (to verify 13+ eligibility), optional height and weight, experience level, training schedule, equipment access, jump focus, unit preferences, and theme settings—all stored locally on your device.</li>
            <li><strong>Jump measurements &amp; workout history:</strong> Recorded jump heights, airtimes, timestamps, chosen takeoff/landing frame metadata, coaching reports, and completed workout logs stored on your device.</li>
            <li><strong>Camera &amp; photo library access:</strong> Used strictly when you record a jump in-app, import a video from your library, or export a recorded video back to your camera roll. Full raw video files remain on your device unless you explicitly opt into cloud video backup.</li>
            <li><strong>Optional share-card preview links:</strong> Sharing directly via image export or saving to Photos stays offline on your device. If you explicitly opt in to generate a shareable preview link for platforms that require link previews, VertLab uploads only your rendered result card image to an unlisted link that is automatically deleted after 90 days.</li>
          </ul>

          <h2>2. AI Processing (Google Gemini &amp; OpenAI) &amp; Explicit Consent</h2>
          <p>VertLab uses automated AI vision and coaching services routed securely through VertLab's Supabase backend to perform two core functions:</p>
          <ul>
            <li><strong>Automated jump frame selection (Google Gemini API):</strong> Identifying exact takeoff and landing frames from selected still images extracted from your 4-second jump clip. Jump height is then calculated deterministically from original video timestamps.</li>
            <li><strong>LeCoach coaching reports &amp; technique feedback (OpenAI):</strong> Reviewing your measured jump metrics, selected jump frames, training profile, and progress history to generate personalized technique weaknesses, improvements, and next-focus recommendations.</li>
          </ul>
          <p><strong>Your explicit consent is required first.</strong> Before VertLab sends any jump images or performance metrics to Google or OpenAI, the app presents a dedicated consent prompt explaining what is shared and with whom. No data is transmitted to AI providers if you decline.</p>
          <p><strong>Data minimization &amp; retention:</strong> VertLab sends only selected extracted still frames and relevant performance metrics—never your full raw video file. Requests use paid API tiers over encrypted HTTPS (with OpenAI saved response storage disabled via <code>store: false</code>). Under Google's paid Gemini API terms and OpenAI's API data usage policy, API inputs and outputs are not used to train their models; however, neither setting guarantees zero retention, and providers may temporarily retain API logs (e.g., up to 30 days) for abuse and safety monitoring under their respective API policies. Minimal operational usage metadata (such as timestamp, model identifier, image count, token count, and latency) is logged on VertLab's backend strictly for usage allowances, rate limiting, abuse prevention, and cost controls.</p>
          <p><strong>Revoking consent:</strong> You can revoke AI sharing consent at any time in the app under <strong>Profile → Settings → AI Data &amp; Privacy</strong>. Once revoked, VertLab immediately stops sending data to Google and OpenAI until you choose to re-enable consent.</p>
          <p>Please avoid capturing bystanders or unrelated personal information in jump videos or coaching prompts.</p>

          <h2>3. Optional Accounts, Cloud Backup &amp; Subscriptions</h2>
          <p>No email account is required to use VertLab locally. If you choose to create an optional cloud backup account, <strong>Supabase</strong> processes your authentication credentials and synced profile, jump history, and training program data. A pseudonymous authentication identifier may also be used to verify paid entitlements without requiring an email address.</p>
          <p>Subscriptions and introductory offers are processed by <strong>Apple App Store</strong>, <strong>Google Play</strong>, and <strong>RevenueCat</strong>. These providers process purchase receipts, entitlement status, subscription identifiers, and technical device metadata to unlock and restore VertLab Pro access. VertLab never receives your payment card number or store password. If you redeem an access code, the code is verified server-side against a cryptographic hash and linked entitlement status.</p>

          <h2>4. Website Waitlist &amp; Support Inquiries</h2>
          <p>When you join the early access waitlist on <code>vertlab.app</code> or email <a href="mailto:support@vertlab.app">support@vertlab.app</a>, we use your email address solely to notify you about launch updates or respond to your support request. We do not sell or share your email address with third-party marketers.</p>
          <p>Waitlist emails are stored securely in Supabase for launch notifications. Contact <a href="mailto:support@vertlab.app">support@vertlab.app</a> to request removal. With your permission, Google Analytics measures website visits and successful waitlist signups. We do not send your email address or form contents to Google Analytics. You can decline analytics using the website prompt, or clear site data to reset your choice.</p>

          <h2>5. Service Providers &amp; Legal Compliance</h2>
          <p>VertLab works with trusted infrastructure and billing providers—including <strong>Supabase</strong>, <strong>Google (Gemini API)</strong>, <strong>OpenAI</strong>, <strong>RevenueCat</strong>, <strong>Apple</strong>, <strong>Google Play</strong>, and our static website hosting providers—solely to deliver measurement, coaching, backups, billing, security, and support. Standard network metadata (such as IP address, app version, and security logs) may be processed to keep the service reliable and secure. When you tap Instagram Stories to share a result card, VertLab passes an Instagram/Meta App ID locally to open the Instagram Story composer; VertLab includes no Meta advertising SDK and transmits no ad-tracking events. VertLab does not sell personal data, does not use personal data for targeted advertising, and displays no third-party ads.</p>

          <h2>6. Data Retention &amp; Your Choices</h2>
          <p>Local app data stays on your device until you clear it, uninstall the app, or use in-app deletion. Optional hosted share-card preview images are automatically deleted after 90 days (or sooner when you delete your account). Backend operational logs and optional cloud backup records are retained only as long as needed to provide the service, enforce rate/cost limits, prevent abuse, and satisfy legal or billing obligations.</p>
          <p>You can revoke camera or photo permissions in your device settings, revoke AI data sharing in VertLab Settings, cancel subscriptions in your App Store or Google Play account settings, or request access, correction, or deletion of your cloud data at any time.</p>

          <h2>7. Deleting Your Account &amp; Data</h2>
          <p>Inside VertLab, open <strong>Profile</strong> and tap <strong>Delete All Local Data &amp; Cloud Account</strong> to permanently erase your local history, recordings, and any linked cloud backup account. You can also submit a deletion request without opening the app by visiting our <a href="../delete-account/">Account &amp; Data Deletion</a> page or emailing <a href="mailto:support@vertlab.app?subject=VertLab%20Data%20Deletion">support@vertlab.app</a>. Deleting app data does not automatically cancel an active App Store or Google Play subscription; please cancel subscriptions separately in your store settings.</p>

          <h2>8. Age Policy &amp; Fitness Disclaimer</h2>
          <p>VertLab is intended for users aged 13 and older. We do not knowingly collect personal information from children under 13; if you believe a child under 13 provided data, email <a href="mailto:support@vertlab.app">support@vertlab.app</a> so we can remove it promptly. VertLab provides general athletic measurement and training information and is not a medical device or a substitute for professional medical advice.</p>

          <h2>9. Contact &amp; Policy Updates</h2>
          <p>If you have questions about this Privacy Policy or your data rights, contact Orious at <a href="mailto:support@vertlab.app">support@vertlab.app</a>. We may update this policy as VertLab evolves; the effective date at the top reflects the latest revision.</p>
        </div>
      </div>
    </section>"""

    privacy_file = ROOT / "privacy" / "index.html"
    privacy_file.parent.mkdir(parents=True, exist_ok=True)
    privacy_file.write_text(
        render_page_shell(
            title="Privacy Policy | VertLab",
            description="VertLab Privacy Policy covering on-device video storage, explicit OpenAI consent for jump analysis and LeCoach, optional 90-day share-card previews, data retention, and account deletion.",
            canonical_path="/privacy/",
            rel_prefix=rel_prefix,
            active_nav="",
            body_html=privacy_body,
            json_ld_blocks=[bc_ld],
        ),
        encoding="utf-8",
    )
    sitemap_urls.append(("/privacy/", "0.60"))

    # 6b. Support & Contact (/support/index.html)
    support_faqs = [
        (
            "How do I get the most accurate vertical jump measurement?",
            "Prop your phone still and film from the side, diagonally, or from behind with your full body, shoes, and floor line clearly visible in good lighting (front-facing also works, though heels are less visible). Recording inside VertLab automatically uses high-frame-rate capture with original timestamps. Under recommended recording conditions, vertical jump measurements are estimates typically within 1–2 inches.",
        ),
        (
            "What is LeCoach and how does it work?",
            "LeCoach reviews your recorded jump measurements, progression trends, and workouts to generate structured coaching reports—highlighting your top technique weaknesses, recent improvements, and next training focus. Coaching recommendations are for general athletic training and informational purposes only, not medical advice.",
        ),
        (
            "How does VertLab handle my videos and privacy?",
            "Full raw videos stay on your device by default. Before VertLab sends extracted still frames or performance metrics to OpenAI for jump analysis or LeCoach reports, we ask for your explicit consent. You can revoke consent anytime in Profile → Settings → AI Data & Privacy.",
        ),
        (
            "How do subscriptions, free trials, and usage allowances work?",
            "VertLab Pro offers monthly and annual plans billed through the Apple App Store or Google Play, with pricing shown in your local currency inside the app. Pro plans include up to 120 jump analyses, 120 technique analyses, and 120 LeCoach reports per rolling monthly cycle (usage limits apply). Eligible free trial users receive reduced allowances of up to 5 jump analyses, 5 technique analyses, and 5 LeCoach reports during the trial. Up to 5 failed or uncertain jump attempts per rolling week are forgiven before counting toward your allowance. Manage or cancel anytime in your store account settings.",
        ),
        (
            "Can I save my recorded jump videos to my phone's camera roll?",
            "Yes. VertLab lets you export recorded jump videos directly to Apple Photos or Android Gallery at their original recorded frame rate (60, 120, or 240 FPS) at normal real-time playback speed.",
        ),
        (
            "How do I delete my account and data?",
            "Open Profile inside VertLab and tap Delete All Local Data & Cloud Account, or follow the steps on our Delete Account page or email support@vertlab.app.",
        ),
    ]
    support_faq_html = "".join(
        f'<details class="faq-card"><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>'
        for q, a in support_faqs
    )
    support_faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in support_faqs
        ],
    }
    bc_html, bc_ld = make_breadcrumbs([("Home", "/"), ("Support", None)], rel_prefix)
    support_body = f"""{bc_html}
    <section class="page-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>VertLab Support</span>
        <h1 class="poster h1">How Can We <span class="red-text">Help?</span></h1>
        <p class="lead" style="max-width:640px;">Questions about jump measurements, LeCoach reports, subscriptions, or privacy? Reach our team directly—we reply to every message.</p>
      </div>
    </section>

    <section>
      <div class="wrap">
        <div class="support-grid">
          <div class="support-card">
            <h2>Direct Support</h2>
            <p>Email the VertLab team directly for help with the iOS or Android app, billing questions, bug reports, or feature requests.</p>
            <div class="support-email-box">
              <a href="mailto:support@vertlab.app">support@vertlab.app</a>
              <button type="button" class="btn btn-ghost" data-copy-email="support@vertlab.app" style="padding:8px 14px;font-size:12.5px;">Copy email</button>
            </div>
            <p style="font-size:13.5px;color:var(--ink-3);margin-bottom:0;">Typical response time: within 1–2 business days. For billing or refund requests, include your platform (iOS or Android) but never send passwords or payment card details.</p>

            <div class="support-links-list">
              <a href="../privacy/"><span>Privacy Policy &amp; AI Consent</span><span>→</span></a>
              <a href="../terms/"><span>Terms of Use</span><span>→</span></a>
              <a href="../delete-account/"><span>Delete Account &amp; Data</span><span>→</span></a>
            </div>
          </div>

          <div class="support-card">
            <h2>Send a Message</h2>
            <p>Fill out the details below to open a pre-filled message straight to <strong>support@vertlab.app</strong>.</p>
            <form class="modal-form" id="support-page-form" style="margin-top:0;" novalidate>
              <div>
                <label for="support-topic" style="display:block;font-size:12px;font-weight:800;color:var(--ink-3);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px;">Topic</label>
                <select id="support-topic" class="modal-input">
                  <option value="General Support">General Support</option>
                  <option value="Jump Measurement Help">Jump Measurement Help</option>
                  <option value="Subscriptions & Billing">Subscriptions &amp; Billing</option>
                  <option value="Privacy & Data Deletion">Privacy &amp; Data Deletion</option>
                  <option value="Feature Idea">Feature Idea</option>
                </select>
              </div>
              <div>
                <label for="support-email" style="display:block;font-size:12px;font-weight:800;color:var(--ink-3);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px;">Your Email</label>
                <input type="email" id="support-email" class="modal-input" placeholder="athlete@example.com" required />
              </div>
              <div>
                <label for="support-message" style="display:block;font-size:12px;font-weight:800;color:var(--ink-3);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px;">Message</label>
                <textarea id="support-message" class="modal-input" rows="4" placeholder="Tell us your device model, what happened, or how we can help..." required></textarea>
              </div>
              <button type="submit" class="btn btn-primary btn-block">Open Email to Support</button>
              <div class="waitlist-status" id="support-form-status" role="status" aria-live="polite"></div>
            </form>
          </div>
        </div>
      </div>
    </section>

    <section class="faq-section" id="faq">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>FAQ</span>
        <h2 class="poster h2" style="margin-top:10px;">Frequently Asked Questions</h2>
        <div class="faq-grid">
          {support_faq_html}
        </div>
      </div>
    </section>"""

    support_file = ROOT / "support" / "index.html"
    support_file.parent.mkdir(parents=True, exist_ok=True)
    support_file.write_text(
        render_page_shell(
            title="Support & FAQ | VertLab",
            description="Get help with VertLab vertical jump measurement, LeCoach coaching reports, subscriptions, usage allowances, privacy controls, and account management.",
            canonical_path="/support/",
            rel_prefix=rel_prefix,
            active_nav="support",
            body_html=support_body,
            json_ld_blocks=[bc_ld, support_faq_ld],
        ),
        encoding="utf-8",
    )
    sitemap_urls.append(("/support/", "0.70"))

    # 6c. Terms of Use (/terms/index.html)
    bc_html, bc_ld = make_breadcrumbs([("Home", "/"), ("Terms of Use", None)], rel_prefix)
    terms_body = f"""{bc_html}
    <section class="page-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>Legal</span>
        <h1 class="poster h1">VertLab Terms of Use</h1>
        <p class="page-meta">Effective December 16, 2026 · Operated by Orious · Contact: <a href="mailto:support@vertlab.app" style="color:var(--red);">support@vertlab.app</a></p>
      </div>
    </section>
    <section>
      <div class="wrap">
        <div class="legal-body">
          <h2>1. Acceptance of Terms</h2>
          <p>By downloading, accessing, or using the VertLab mobile application or website (<code>vertlab.app</code>), operated by Orious ("we," "us," or "our"), you agree to these Terms of Use and our <a href="../privacy/">Privacy Policy</a>. If you do not agree, do not use VertLab.</p>

          <h2>2. Eligibility</h2>
          <p>You must be at least 13 years old to use VertLab. If you are under the age of legal majority in your jurisdiction, you must have permission from a parent or legal guardian to use the app and purchase any subscription.</p>

          <h2>3. Fitness, Safety &amp; Measurement Accuracy</h2>
          <div class="legal-callout">
            <strong>Important athletic safety notice:</strong> Vertical jumping, strength training, and plyometric workouts carry an inherent risk of injury. VertLab provides general athletic measurement and training information—it is <strong>not</strong> a medical device, clinical diagnostic tool, or substitute for professional medical or certified coaching advice.
          </div>
          <p>Consult a qualified healthcare professional before starting any intensive jumping or strength program, especially if you have a history of knee, ankle, tendon, or back injuries. Stop exercising immediately if you experience sharp pain, dizziness, or discomfort.</p>
          <p><strong>Measurement accuracy:</strong> Vertical jump heights, airtimes, and related metrics generated by VertLab are <strong>estimates</strong>, typically within <strong>1–2 inches</strong> under recommended recording conditions (a fixed camera, clear side, diagonal, or rear angle, full body and shoes in frame, good lighting, and consistent takeoff and landing posture). VertLab measurements are not laboratory, optical-motion-capture, or force-plate certified, and actual accuracy varies with filming angle, lighting, motion blur, camera frame rate, and jump mechanics. You are encouraged to review and confirm detected takeoff and landing frames before saving results.</p>

          <h2>4. Subscriptions, Free Trials &amp; AI Usage Allowances</h2>
          <ul>
            <li><strong>VertLab Pro plans:</strong> Paid features are offered via auto-renewing monthly and annual subscriptions purchased through the Apple App Store or Google Play. Current pricing is displayed in your local currency inside the app before checkout.</li>
            <li><strong>AI usage limits:</strong> Automated jump analysis, technique analysis, and LeCoach coaching reports are subject to fair-use monthly allowances—currently up to <strong>120 jump analyses</strong>, <strong>120 technique analyses</strong>, and <strong>120 LeCoach reports</strong> per rolling monthly cycle anchored to your signup date. Eligible new users who have not previously subscribed may also receive 1 complimentary onboarding jump analysis. Allowances may be reasonably adjusted over time to protect service reliability and performance.</li>
            <li><strong>Free trials &amp; reduced allowances:</strong> Where offered by the Apple App Store or Google Play, eligible new subscribers may receive an introductory free trial. Free trial users receive reduced usage allowances—currently up to <strong>5 jump analyses</strong>, <strong>5 technique analyses</strong>, and <strong>5 LeCoach reports</strong> during the trial period. Full monthly allowances unlock once your paid subscription begins. Unless canceled at least 24 hours before the end of the trial or billing period, your subscription automatically renews at the stated store price.</li>
            <li><strong>Failed &amp; unsuccessful analyses:</strong> If a jump clip cannot be reliably analyzed (for example, due to cropped feet, excessive blur, poor lighting, or a temporary service error), up to <strong>5 failed or uncertain jump attempts per rolling 7-day period are forgiven</strong> and do not count against your allowance. Unsuccessful attempts beyond 5 in a rolling week count toward your monthly allowance to prevent automated abuse. Reviewing or manually adjusting takeoff and landing frames on-device does not consume additional AI allowances.</li>
            <li><strong>Managing &amp; canceling:</strong> Subscriptions are billed and managed through your Apple ID or Google Play account settings. Uninstalling the app or deleting your VertLab account does not automatically cancel an active store subscription.</li>
            <li><strong>Refunds:</strong> Refunds are handled directly by Apple or Google Play under their respective store policies.</li>
          </ul>

          <h2>5. AI Features, Coaching Disclaimer &amp; User Consent</h2>
          <p><strong>General athletic training only — not medical advice:</strong> LeCoach coaching reports, technique feedback, phase breakdowns, and personalized training programs are AI-generated recommendations intended strictly for general athletic training and informational purposes. They are <strong>not</strong> medical advice, physical therapy, injury rehabilitation, or clinical diagnosis, and should always be combined with sound athletic judgment and professional guidance where appropriate.</p>
          <p>Automated jump frame analysis, technique feedback, and LeCoach coaching reports rely on third-party AI processing (Google Gemini API and OpenAI) and require your explicit consent in the app. You may grant or revoke consent anytime in <strong>Profile → Settings → AI Data &amp; Privacy</strong>.</p>
          <p>If you choose to create an optional hosted share-card preview link for social sharing, you represent that you have the right to share that image; hosted preview cards are unlisted and automatically deleted after 90 days.</p>

          <h2>6. Acceptable Use</h2>
          <p>You agree not to misuse VertLab, attempt to reverse-engineer or disrupt our backend services, bypass usage allowances, rate limits, or subscription entitlements, share revocable access codes without authorization, or upload unlawful, harmful, or non-consensual recordings of other people.</p>

          <h2>7. Intellectual Property</h2>
          <p>All VertLab branding, software, designs, training frameworks, illustrations, calculators, and editorial content are owned by Orious or its licensors and protected by applicable intellectual property laws. You retain ownership of the videos you record on your device.</p>

          <h2 id="dmca">8. Copyright Infringement &amp; DMCA Takedown Policy</h2>
          <p>Orious respects the intellectual property rights of others and responds promptly to valid notices of alleged copyright infringement under the Digital Millennium Copyright Act (17 U.S.C. § 512) regarding any user-uploaded content, including hosted share-card preview images or cloud-backed media.</p>
          <p>To submit a copyright takedown notice, email our Copyright / DMCA Designated Agent at <a href="mailto:support@vertlab.app?subject=DMCA%20Takedown%20Notice">support@vertlab.app</a> (Attn: Copyright / DMCA Agent, Orious) with:</p>
          <ul>
            <li>Identification of the copyrighted work claimed to have been infringed;</li>
            <li>Identification of the material claimed to be infringing, including the specific share-card URL or enough detail to locate it;</li>
            <li>Your name, mailing address, telephone number, and email address;</li>
            <li>A statement that you have a good-faith belief that the disputed use is not authorized by the copyright owner, its agent, or the law;</li>
            <li>A statement, made under penalty of perjury, that the information in your notice is accurate and that you are the copyright owner or authorized to act on the owner's behalf; and</li>
            <li>Your physical or electronic signature.</li>
          </ul>
          <p>Upon receiving a valid notice, we will promptly remove or disable access to the material and, in appropriate circumstances, terminate accounts of repeat infringers.</p>

          <h2>9. Termination &amp; Account Deletion</h2>
          <p>You may stop using VertLab or delete your data at any time through in-app <strong>Profile → Delete All Local Data &amp; Cloud Account</strong> or our <a href="../delete-account/">Account Deletion page</a>. We may suspend or terminate access if these Terms are violated or to protect service security.</p>

          <h2>10. Disclaimers &amp; Limitation of Liability</h2>
          <p>VertLab is provided "as is" and "as available" without warranties of any kind, whether express or implied. To the maximum extent permitted by applicable law, Orious shall not be liable for any indirect, incidental, special, consequential, or punitive damages, or for personal injury arising from physical training performed outside our supervision.</p>

          <h2>11. Changes &amp; Contact</h2>
          <p>We may update these Terms of Use from time to time; continued use after updates take effect constitutes acceptance of the revised terms. Questions can be directed to <a href="mailto:support@vertlab.app">support@vertlab.app</a>.</p>
        </div>
      </div>
    </section>"""

    terms_file = ROOT / "terms" / "index.html"
    terms_file.parent.mkdir(parents=True, exist_ok=True)
    terms_file.write_text(
        render_page_shell(
            title="Terms of Use | VertLab",
            description="VertLab Terms of Use covering vertical jump measurement accuracy estimates, AI usage allowances, free trial limits, failed analyses, coaching disclaimers, and subscriptions.",
            canonical_path="/terms/",
            rel_prefix=rel_prefix,
            active_nav="",
            body_html=terms_body,
            json_ld_blocks=[bc_ld],
        ),
        encoding="utf-8",
    )
    sitemap_urls.append(("/terms/", "0.55"))

    # 6d. Delete Account & Data (/delete-account/index.html)
    bc_html, bc_ld = make_breadcrumbs([("Home", "/"), ("Delete Account", None)], rel_prefix)
    delete_body = f"""{bc_html}
    <section class="page-hero">
      <div class="wrap">
        <span class="kicker"><span class="slashes"><i></i><i></i></span>Account &amp; Data Rights</span>
        <h1 class="poster h1">Delete Your VertLab Account &amp; Data</h1>
        <p class="page-meta">Operated by Orious · Contact: <a href="mailto:support@vertlab.app" style="color:var(--red);">support@vertlab.app</a></p>
      </div>
    </section>
    <section>
      <div class="wrap">
        <div class="legal-body">
          <p>You can permanently delete your VertLab local data and any optional linked cloud backup account either directly inside the mobile app or by submitting a request below without opening the app.</p>

          <h2>Option 1: Delete Directly Inside the App (Fastest)</h2>
          <ul>
            <li>Open VertLab and go to the <strong>Profile</strong> tab.</li>
            <li>If you enabled optional cloud backup, make sure you are signed in to your backup account.</li>
            <li>Scroll to the bottom of Settings and tap <strong>Delete All Local Data &amp; Cloud Account</strong>, then confirm.</li>
          </ul>
          <p>This permanently deletes your local athlete profile, saved jump measurements, recordings, coaching history, workout logs, and requests deletion of your linked cloud account and backup records.</p>

          <h2>Option 2: Request Deletion Outside the App</h2>
          <p>Email <a href="mailto:support@vertlab.app?subject=VertLab%20Account%20and%20Data%20Deletion">support@vertlab.app</a> with the subject line <strong>VertLab Account and Data Deletion</strong>. Please include:</p>
          <ul>
            <li>The email address associated with your optional VertLab cloud backup account (if applicable).</li>
            <li>Whether you want your entire cloud account deleted or specific backup records removed.</li>
          </ul>
          <p>Never send passwords or payment details by email. We may verify account ownership before deleting cloud records.</p>

          <h2>What Is Deleted &amp; Important Notes</h2>
          <ul>
            <li><strong>Cloud records removed:</strong> Linked profile metadata, synced jump measurements, and synced training history.</li>
            <li><strong>Local-only data:</strong> Videos and history stored exclusively on your phone must be removed from your device (via in-app deletion or uninstalling the app).</li>
            <li><strong>Retained records:</strong> Store transaction receipts and minimal security or legal compliance records may be retained where required by law or store policies.</li>
            <li><strong>Subscriptions:</strong> Deleting your VertLab data does <strong>not</strong> automatically cancel an active Apple App Store or Google Play subscription. Please cancel separately in your store account settings.</li>
          </ul>
          <p>Read full details in our <a href="../privacy/">Privacy Policy</a> or visit <a href="../support/">VertLab Support</a>.</p>
        </div>
      </div>
    </section>"""

    delete_file = ROOT / "delete-account" / "index.html"
    delete_file.parent.mkdir(parents=True, exist_ok=True)
    delete_file.write_text(
        render_page_shell(
            title="Delete Account & Data | VertLab",
            description="How to permanently delete your VertLab local jump history, recordings, and optional cloud backup account inside or outside the app.",
            canonical_path="/delete-account/",
            rel_prefix=rel_prefix,
            active_nav="",
            body_html=delete_body,
            json_ld_blocks=[bc_ld],
        ),
        encoding="utf-8",
    )
    sitemap_urls.append(("/delete-account/", "0.40"))

    # 7. Write sitemap.xml & robots.txt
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
""",
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )

    print(
        f"Built VertLab SEO site: {len(articles)} articles, {len(pillars)} pillar hubs, "
        f"{len(tools)} interactive tools, /blog/, /tools/, /privacy/, /support/, /terms/, /delete-account/, "
        f"sitemap.xml ({len(sitemap_urls)} URLs), robots.txt"
    )


if __name__ == "__main__":
    build()
