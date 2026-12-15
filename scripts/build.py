#!/usr/bin/env python3
"""Build the static magazine website (_site/) for 信息先知 · 晚间日报."""
from __future__ import annotations

import html
import pathlib
import re
import shutil
from collections import defaultdict
from datetime import datetime, timezone

from sync_indexes import REPO_URL, SITE_URL, format_month_cn, load_issues

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
BASE_PATH = "/info-oracle"


CSS = r"""
:root {
  --bg: #FAF8F4;
  --surface: #FFFFFF;
  --surface-soft: #F3EFE7;
  --border: #E7E1D6;
  --text: #1C1917;
  --text-muted: #57534E;
  --text-faint: #78716C;
  --accent: #B45309;
  --accent-soft: rgba(180, 83, 9, 0.09);
  --accent-border: rgba(180, 83, 9, 0.35);
  --code-bg: #1E1B18;
  --code-fg: #F5F2EB;
  --shadow: 0 1px 2px rgba(28, 25, 23, 0.04), 0 8px 24px rgba(28, 25, 23, 0.05);
  --font-serif: "Noto Serif SC", "Songti SC", "STSong", "Source Han Serif SC", Georgia, serif;
  --font-sans: "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, monospace;
}

[data-theme="dark"] {
  --bg: #131110;
  --surface: #1C1917;
  --surface-soft: #24201D;
  --border: #312C27;
  --text: #ECE8E1;
  --text-muted: #B6AFA6;
  --text-faint: #8C857B;
  --accent: #F59E0B;
  --accent-soft: rgba(245, 158, 11, 0.12);
  --accent-border: rgba(245, 158, 11, 0.4);
  --code-bg: #0D0C0B;
  --code-fg: #F3EFE7;
  --shadow: 0 2px 16px rgba(0, 0, 0, 0.35);
}

* { box-sizing: border-box; }

html {
  scroll-behavior: smooth;
  background: var(--bg);
  color: var(--text);
  font-family: var(--font-sans);
  -webkit-font-smoothing: antialiased;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  line-height: 1.82;
  font-size: 16.5px;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

a {
  color: var(--accent);
  text-decoration: none;
  text-underline-offset: 3px;
}
a:hover { text-decoration: underline; }

.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  background: color-mix(in srgb, var(--bg) 86%, transparent);
  border-bottom: 1px solid var(--border);
}

.topbar-inner {
  max-width: 960px;
  margin: 0 auto;
  padding: 0.78rem 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.brand {
  font-family: var(--font-serif);
  font-weight: 700;
  font-size: 1.12rem;
  letter-spacing: 0.04em;
  color: var(--text);
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}
.brand:hover { text-decoration: none; color: var(--accent); }
.brand-mark { color: var(--accent); }

.nav {
  display: flex;
  align-items: center;
  gap: 1.15rem;
  flex-wrap: wrap;
  font-size: 0.92rem;
}
.nav a {
  color: var(--text-muted);
  font-weight: 500;
}
.nav a:hover, .nav a.active {
  color: var(--accent);
  text-decoration: none;
}

.theme-btn {
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-muted);
  border-radius: 999px;
  padding: 0.28rem 0.72rem;
  font-size: 0.82rem;
  cursor: pointer;
  transition: border-color 0.15s ease, color 0.15s ease;
}
.theme-btn:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.container {
  width: 100%;
  max-width: 820px;
  margin: 0 auto;
  padding: 2.2rem 1.25rem 4rem;
  flex: 1;
}

.container.wide { max-width: 960px; }

.hero {
  padding: 1.6rem 0 2rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 2.2rem;
}

.hero-eyebrow {
  font-size: 0.82rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--accent);
  font-weight: 600;
  margin-bottom: 0.55rem;
}

.hero h1 {
  font-family: var(--font-serif);
  font-size: clamp(1.9rem, 4vw, 2.55rem);
  line-height: 1.28;
  margin: 0 0 0.75rem;
  letter-spacing: 0.02em;
}

.hero p {
  color: var(--text-muted);
  margin: 0;
  max-width: 660px;
  font-size: 1rem;
}

.section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  margin: 2.4rem 0 1rem;
  border-bottom: 1px solid var(--border);
  padding-bottom: 0.45rem;
}

.section-head h2 {
  font-family: var(--font-serif);
  font-size: 1.25rem;
  margin: 0;
  letter-spacing: 0.02em;
}

.section-head .sub {
  font-size: 0.86rem;
  color: var(--text-faint);
}

.featured-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-left: 4px solid var(--accent);
  border-radius: 14px;
  padding: 1.6rem 1.75rem;
  box-shadow: var(--shadow);
  margin-bottom: 2.2rem;
}

.featured-meta {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-wrap: wrap;
  font-size: 0.86rem;
  color: var(--text-faint);
  margin-bottom: 0.6rem;
}

.badge {
  display: inline-block;
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.15rem 0.58rem;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent);
  border: 1px solid var(--accent-border);
}

.pill {
  display: inline-block;
  font-size: 0.82rem;
  padding: 0.18rem 0.6rem;
  border-radius: 6px;
  background: var(--surface-soft);
  color: var(--text-muted);
  border: 1px solid var(--border);
  margin: 0.2rem 0.3rem 0.2rem 0;
}

.featured-title {
  font-family: var(--font-serif);
  font-size: 1.48rem;
  margin: 0.2rem 0 0.75rem;
  line-height: 1.38;
}

.featured-title a { color: var(--text); }
.featured-title a:hover { color: var(--accent); text-decoration: none; }

.featured-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.85rem;
  margin: 1rem 0 1.2rem;
}

.mini-box {
  background: var(--surface-soft);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.78rem 0.95rem;
  font-size: 0.9rem;
}

.mini-label {
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--accent);
  letter-spacing: 0.04em;
  margin-bottom: 0.25rem;
}

.cta-row {
  display: flex;
  gap: 0.8rem;
  flex-wrap: wrap;
  align-items: center;
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.48rem 1rem;
  border-radius: 8px;
  font-size: 0.9rem;
  font-weight: 600;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
}
.btn:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
.btn.primary {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}
.btn.primary:hover { opacity: 0.92; color: #FFFFFF; }

.month-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 1rem;
}

.month-card {
  display: block;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1.15rem 1.25rem;
  box-shadow: var(--shadow);
  transition: transform 0.14s ease, border-color 0.14s ease;
  color: var(--text);
}
.month-card:hover {
  transform: translateY(-2px);
  border-color: var(--accent);
  text-decoration: none;
}
.month-card-title {
  font-family: var(--font-serif);
  font-size: 1.18rem;
  font-weight: 700;
  margin-bottom: 0.25rem;
}
.month-card-meta {
  font-size: 0.85rem;
  color: var(--text-faint);
}

.month-tabs {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  margin: 1rem 0 1.6rem;
}
.month-tab {
  padding: 0.35rem 0.85rem;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-muted);
  font-size: 0.88rem;
  font-weight: 500;
}
.month-tab:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
.month-tab.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}

.issue-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.issue-row {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1.15rem 1.35rem;
  transition: border-color 0.14s ease;
}
.issue-row:hover { border-color: var(--accent-border); }

.issue-row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.55rem;
}

.issue-date {
  font-family: var(--font-serif);
  font-size: 1.16rem;
  font-weight: 700;
  color: var(--text);
}
.issue-date:hover { color: var(--accent); text-decoration: none; }

.issue-facts {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 0.34rem;
  font-size: 0.93rem;
  color: var(--text-muted);
}
.issue-facts strong { color: var(--text); }

/* Article Typography */
.breadcrumb {
  font-size: 0.86rem;
  color: var(--text-faint);
  margin-bottom: 1.2rem;
  display: flex;
  gap: 0.45rem;
  flex-wrap: wrap;
  align-items: center;
}
.breadcrumb a { color: var(--text-muted); }
.breadcrumb a:hover { color: var(--accent); }

.article {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: clamp(1.4rem, 4vw, 2.8rem);
  box-shadow: var(--shadow);
}

.article h1 {
  font-family: var(--font-serif);
  font-size: clamp(1.65rem, 3.6vw, 2.15rem);
  line-height: 1.32;
  margin: 0 0 1rem;
  letter-spacing: 0.02em;
}

.article h2 {
  font-family: var(--font-serif);
  font-size: 1.38rem;
  line-height: 1.38;
  margin: 2.2rem 0 1rem;
  padding-bottom: 0.42rem;
  border-bottom: 1px solid var(--border);
  color: var(--text);
}

.article h3 {
  font-family: var(--font-serif);
  font-size: 1.14rem;
  line-height: 1.45;
  margin: 1.6rem 0 0.7rem;
  color: var(--text);
}

.article h4 {
  font-family: var(--font-serif);
  font-size: 1.02rem;
  margin: 1.5rem 0 0.6rem;
  color: var(--accent);
}

.article p { margin: 0 0 1rem; }

.article img {
  max-width: 100%;
  height: auto;
  display: block;
  margin: 1.2rem auto;
  border-radius: 10px;
  border: 1px solid var(--border);
  box-shadow: var(--shadow);
}

.article hr {
  border: none;
  border-top: 1px solid var(--border);
  margin: 2rem 0;
}

.article blockquote {
  margin: 1.2rem 0;
  padding: 0.9rem 1.15rem;
  background: var(--surface-soft);
  border-left: 3.5px solid var(--accent);
  border-radius: 0 10px 10px 0;
  color: var(--text);
}
.article blockquote p:last-child { margin-bottom: 0; }

.article ul, .article ol {
  padding-left: 1.35rem;
  margin: 0.5rem 0 1.1rem;
}
.article li { margin-bottom: 0.45rem; }

.article code {
  font-family: var(--font-mono);
  font-size: 0.86em;
  background: var(--surface-soft);
  padding: 0.12rem 0.38rem;
  border-radius: 5px;
  border: 1px solid var(--border);
}

.code-wrap {
  position: relative;
  margin: 1.25rem 0;
}

.article pre {
  background: var(--code-bg);
  color: var(--code-fg);
  padding: 1.2rem 1.25rem;
  border-radius: 12px;
  overflow-x: auto;
  line-height: 1.65;
  font-size: 0.88rem;
  margin: 0;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.article pre code {
  background: transparent;
  border: none;
  padding: 0;
  color: inherit;
  font-size: inherit;
}

.copy-btn {
  position: absolute;
  top: 0.65rem;
  right: 0.65rem;
  background: rgba(255, 255, 255, 0.12);
  color: #F5F2EB;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 6px;
  padding: 0.25rem 0.62rem;
  font-size: 0.76rem;
  cursor: pointer;
  backdrop-filter: blur(4px);
}
.copy-btn:hover { background: var(--accent); border-color: var(--accent); }

.table-wrap {
  width: 100%;
  overflow-x: auto;
  margin: 1.2rem 0;
}

.article table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.93rem;
}

.article th, .article td {
  text-align: left;
  padding: 0.68rem 0.85rem;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}

.article th {
  background: var(--surface-soft);
  font-weight: 600;
  color: var(--text);
}

.pager {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  margin-top: 1.8rem;
  flex-wrap: wrap;
}

.footer {
  border-top: 1px solid var(--border);
  padding: 1.6rem 1.25rem;
  text-align: center;
  font-size: 0.85rem;
  color: var(--text-faint);
}

@media (max-width: 640px) {
  body { font-size: 15.5px; }
  .topbar-inner { padding: 0.65rem 1rem; }
  .container { padding: 1.4rem 0.9rem 3rem; }
  .featured-card { padding: 1.2rem; }
}
"""

JS = r"""
(function() {
  const key = 'info-oracle-theme';
  const root = document.documentElement;
  const saved = localStorage.getItem(key);
  const preferDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  const initial = saved || (preferDark ? 'dark' : 'light');
  root.setAttribute('data-theme', initial);

  function updateBtn() {
    const btn = document.getElementById('theme-toggle');
    if (!btn) return;
    const isDark = root.getAttribute('data-theme') === 'dark';
    btn.textContent = isDark ? '☀ 亮色' : '☾ 暗色';
  }

  document.addEventListener('DOMContentLoaded', function() {
    updateBtn();
    const btn = document.getElementById('theme-toggle');
    if (btn) {
      btn.addEventListener('click', function() {
        const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        root.setAttribute('data-theme', next);
        localStorage.setItem(key, next);
        updateBtn();
      });
    }

    document.querySelectorAll('.article pre').forEach(function(pre) {
      const wrap = document.createElement('div');
      wrap.className = 'code-wrap';
      pre.parentNode.insertBefore(wrap, pre);
      wrap.appendChild(pre);
      const copy = document.createElement('button');
      copy.className = 'copy-btn';
      copy.type = 'button';
      copy.textContent = '复制模板';
      copy.addEventListener('click', function() {
        const text = pre.innerText;
        navigator.clipboard.writeText(text).then(function() {
          copy.textContent = '已复制 ✓';
          setTimeout(function() { copy.textContent = '复制模板'; }, 1800);
        });
      });
      wrap.appendChild(copy);
    });

    document.querySelectorAll('.article table').forEach(function(tbl) {
      const wrap = document.createElement('div');
      wrap.className = 'table-wrap';
      tbl.parentNode.insertBefore(wrap, tbl);
      wrap.appendChild(tbl);
    });
  });
})();
"""


def render_inline(text: str) -> str:
    """Render inline Markdown (code, math, images, links, bold, italic) safely."""
    tokens: list[str] = []

    def stash(html_frag: str) -> str:
        idx = len(tokens)
        tokens.append(html_frag)
        return f"\x00TOK{idx}\x00"

    # 1. Inline code spans
    text = re.sub(
        r"`([^`\n]+)`",
        lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"),
        text,
    )
    # 2. Inline / display math spans (leave raw delimiters for KaTeX)
    text = re.sub(
        r"\$\$[\s\S]+?\$\$|\$(?!\s)([^\$\n]+?)(?<!\s)\$",
        lambda m: stash(html.escape(m.group(0))),
        text,
    )
    # 3. Images ![alt](url)
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)\)",
        lambda m: stash(
            f'<img src="{html.escape(m.group(2), quote=True)}" alt="{html.escape(m.group(1), quote=True)}" loading="lazy" />'
        ),
        text,
    )
    # 4. Links [label](url)
    def repl_link(m: re.Match[str]) -> str:
        label = render_inline(m.group(1))
        url = html.escape(m.group(2), quote=True)
        ext = ' target="_blank" rel="noopener"' if url.startswith(("http://", "https://")) else ""
        return stash(f'<a href="{url}"{ext}>{label}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", repl_link, text)

    # Escape remaining plain HTML characters
    text = html.escape(text)
    # 5. Bold & italic
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", text)

    # Restore stashed fragments
    for idx, frag in enumerate(tokens):
        text = text.replace(f"\x00TOK{idx}\x00", frag)
    return text


def md_to_html(md_text: str) -> str:
    """Zero-dependency Markdown-to-HTML converter supporting headings, quotes, tables, lists, and code blocks."""
    cleaned = re.sub(
        r"\n---\s*\n(?:🗂️\s*\*\*往期档案\*\*|🌐\s*\*\*公开阅读与索引\*\*)：.*$",
        "",
        md_text.strip(),
        flags=re.S,
    )
    lines = cleaned.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            i += 1
            code_lines: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$|^\*{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Heading
        hm = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{render_inline(hm.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            # Group quote lines into paragraphs separated by blank lines
            paras: list[list[str]] = [[]]
            for ql in q_lines:
                if not ql.strip():
                    if paras[-1]:
                        paras.append([])
                else:
                    paras[-1].append(ql)
            inner = "".join(
                "<p>" + "<br />".join(render_inline(x) for x in p) + "</p>"
                for p in paras
                if p
            )
            out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # Markdown Table
        if (
            stripped.startswith("|")
            and i + 1 < n
            and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip())
        ):
            def split_row(r: str) -> list[str]:
                r = r.strip().strip("|")
                return [c.strip() for c in re.split(r"(?<!\\)\|", r)]

            headers = split_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            thead = "".join(f"<th>{render_inline(c)}</th>" for c in headers)
            tbody_rows = []
            for r in rows:
                tds = "".join(f"<td>{render_inline(c)}</td>" for c in r)
                tbody_rows.append(f"<tr>{tds}</tr>")
            out.append(
                f"<table><thead><tr>{thead}</tr></thead><tbody>{''.join(tbody_rows)}</tbody></table>"
            )
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_lines = [re.sub(r"^\d+\.\s+", "", lines[i].strip())]
                i += 1
                while (
                    i < n
                    and lines[i].startswith(("   ", "\t"))
                    and lines[i].strip()
                    and not re.match(r"^\d+\.\s+|^[-*]\s+", lines[i].strip())
                ):
                    item_lines.append(lines[i].strip())
                    i += 1
                items.append(f"<li>{'<br />'.join(render_inline(x) for x in item_lines)}</li>")
            out.append(f"<ol>{''.join(items)}</ol>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                item_lines = [re.sub(r"^[-*]\s+", "", lines[i].strip())]
                i += 1
                while (
                    i < n
                    and lines[i].startswith(("  ", "\t"))
                    and lines[i].strip()
                    and not re.match(r"^[-*]\s+|^\d+\.\s+", lines[i].strip())
                ):
                    item_lines.append(lines[i].strip())
                    i += 1
                items.append(f"<li>{'<br />'.join(render_inline(x) for x in item_lines)}</li>")
            out.append(f"<ul>{''.join(items)}</ul>")
            continue

        # Paragraph
        p_lines: list[str] = []
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("```", "#", ">", "|"))
            and not re.match(r"^-{3,}$|^\*{3,}$|^\d+\.\s+|^[-*]\s+", lines[i].strip())
        ):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{'<br />'.join(render_inline(x) for x in p_lines)}</p>")

    return "\n".join(out)


def render_shell(
    title: str,
    body_html: str,
    latest_month: str,
    active_nav: str = "",
    wide: bool = False,
    katex: bool = False,
) -> str:
    katex_head = ""
    if katex:
        katex_head = (
            '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">\n'
            '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>\n'
            '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" '
            'onload="renderMathInElement(document.body,{delimiters:[{left:\'$$\',right:\'$$\',display:true},{left:\'$\',right:\'$\',display:false}]});"></script>'
        )

    def cls(name: str) -> str:
        return ' class="active"' if active_nav == name else ""

    month_href = f"{BASE_PATH}/months/{latest_month}/" if latest_month else f"{BASE_PATH}/"
    container_cls = "container wide" if wide else "container"
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)}</title>
  <link rel="alternate" type="application/rss+xml" title="信息先知 · 晚间日报" href="{BASE_PATH}/feed.xml" />
  <style>{CSS}</style>
  {katex_head}
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="{BASE_PATH}/"><span class="brand-mark">✦</span> 信息先知</a>
      <nav class="nav">
        <a href="{BASE_PATH}/"{cls("home")}>首页</a>
        <a href="{month_href}"{cls("months")}>月度索引</a>
        <a href="{BASE_PATH}/fables/"{cls("fables")}>寓言库</a>
        <a href="{BASE_PATH}/prompts/"{cls("prompts")}>提示词库</a>
        <a href="{BASE_PATH}/feed.xml">RSS</a>
        <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
        <button id="theme-toggle" class="theme-btn" type="button">☾ 暗色</button>
      </nav>
    </div>
  </header>
  <main class="{container_cls}">
    {body_html}
  </main>
  <footer class="footer">
    ✦ 信息先知 · 晚间日报 ｜ 每日 20:00（北京时间）自动更新 · Google × OpenAI × Anthropic ｜
    <a href="{REPO_URL}" target="_blank" rel="noopener">查看 Markdown 源文件</a>
  </footer>
  <script>{JS}</script>
</body>
</html>
"""


def issue_row_html(it: dict[str, str]) -> str:
    d = it["date"]
    issue_tag = f"第 {it['issue_no']} 期" if it["issue_no"] else ""
    facts = [
        f"<li><strong>深度知识</strong>：{html.escape(it['antigravity_title'])} ／ {html.escape(it['codex_title'])}" + (f" ／ {html.escape(it['claude_title'])}" if it.get("claude_title") else "") + "</li>",
    ]
    if it["fable_title"]:
        facts.append(
            f"<li><strong>概念寓言</strong>：{html.escape(it['fable_title'])} — {html.escape(it['fable_concept'])}（{html.escape(it['fable_field'])}）</li>"
        )
    facts.append(
        f"<li><strong>人物雷达</strong>：{html.escape(it['person_name'])}"
        + (f"（{html.escape(it['person_tag'])}）" if it["person_tag"] else "")
        + "</li>"
    )
    facts.append(
        f"<li><strong>魔力提示词</strong>：{html.escape(it['prompt_name'])}"
        + (f" — {html.escape(it['prompt_scene'])}" if it["prompt_scene"] else "")
        + "</li>"
    )
    return f"""
    <article class="issue-row">
      <div class="issue-row-top">
        <a class="issue-date" href="{BASE_PATH}/issues/{d}/">{d}</a>
        <div>
          {f'<span class="badge">{html.escape(issue_tag)}</span>' if issue_tag else ''}
          <a class="btn" style="padding:0.22rem 0.65rem;font-size:0.82rem;margin-left:0.4rem;" href="{BASE_PATH}/issues/{d}/">阅读全文 →</a>
        </div>
      </div>
      <ul class="issue-facts">{"".join(facts)}</ul>
    </article>
    """


def build_home(issues: list[dict[str, str]], by_month: dict[str, list[dict[str, str]]]) -> str:
    months_sorted = sorted(by_month.keys(), reverse=True)
    latest = issues[0] if issues else None
    featured_html = ""
    if latest:
        d = latest["date"]
        ym = latest["month"]
        pills = "".join(
            f'<span class="pill">{html.escape(p.strip().strip("`"))}</span>'
            for p in re.split(r"[·|]", latest["highlights"])
            if p.strip()
        )
        fable_box = ""
        if latest["fable_title"]:
            fable_box = f"""
            <div class="mini-box">
              <div class="mini-label">02 · 概念寓言</div>
              <div><strong>{html.escape(latest['fable_title'])}</strong><br><span style="color:var(--text-faint);font-size:0.84rem;">{html.escape(latest['fable_field'])}</span></div>
            </div>"""
        featured_html = f"""
        <section class="featured-card">
          <div class="featured-meta">
            <span class="badge">最新一期</span>
            <span>{d}</span>
            {f'<span>· 第 {html.escape(latest["issue_no"])} 期</span>' if latest["issue_no"] else ''}
          </div>
          <h2 class="featured-title"><a href="{BASE_PATH}/issues/{d}/">信息先知 · {d} 晚间日报</a></h2>
          <div style="margin-bottom:0.8rem;">{pills}</div>
          <div class="featured-grid">
            <div class="mini-box">
              <div class="mini-label">01 · 三模型深度知识</div>
              <div>{html.escape(latest['antigravity_title'])}</div>
            </div>
            {fable_box}
            <div class="mini-box">
              <div class="mini-label">03 · 人物雷达</div>
              <div><strong>{html.escape(latest['person_name'])}</strong></div>
            </div>
            <div class="mini-box">
              <div class="mini-label">04 · 魔力提示词</div>
              <div>{html.escape(latest['prompt_name'])}</div>
            </div>
          </div>
          <div class="cta-row">
            <a class="btn primary" href="{BASE_PATH}/issues/{d}/">立即阅读本期全文 →</a>
            <a class="btn" href="{BASE_PATH}/months/{ym}/">浏览 {ym} 月度索引</a>
          </div>
        </section>
        """

    month_cards = []
    for ym in months_sorted:
        items = by_month[ym]
        fable_cnt = sum(1 for x in items if x["fable_title"])
        month_cards.append(
            f"""
            <a class="month-card" href="{BASE_PATH}/months/{ym}/">
              <div class="month-card-title">{format_month_cn(ym)}</div>
              <div class="month-card-meta">{ym} 月度总索引 · {len(items)} 期日报{f' · {fable_cnt} 篇寓言' if fable_cnt else ''}</div>
            </a>
            """
        )

    recent_rows = "".join(issue_row_html(it) for it in issues[:8])

    return f"""
    <section class="hero">
      <div class="hero-eyebrow">DAILY INTELLIGENCE BRIEFING · 每日 20:00 自动发布</div>
      <h1>✦ 信息先知 · 晚间日报</h1>
      <p>联合 Google（Antigravity）、OpenAI（Codex）与 Anthropic（Claude Opus）打造的每日高密度知识杂志：三模型深度冷知识、未知领域研究生级概念寓言、全球有趣人物雷达，以及可直接复制的科技/编程魔力提示词。</p>
    </section>
    {featured_html}
    <div class="section-head">
      <h2>按月归档索引</h2>
      <span class="sub">每月独立索引文件，点击进入该月目录</span>
    </div>
    <section class="month-grid">{"".join(month_cards)}</section>
    <div class="section-head">
      <h2>最近更新</h2>
      <span class="sub">共收录 {len(issues)} 期</span>
    </div>
    <section class="issue-list">{recent_rows}</section>
    """


def build_month_page(ym: str, items: list[dict[str, str]], all_months: list[str]) -> str:
    cn = format_month_cn(ym)
    tabs = "".join(
        f'<a class="month-tab{" active" if m == ym else ""}" href="{BASE_PATH}/months/{m}/">{m}</a>'
        for m in all_months
    )
    rows = "".join(issue_row_html(it) for it in items)
    return f"""
    <div class="breadcrumb">
      <a href="{BASE_PATH}/">首页</a> <span>/</span> <span>{cn}月度总索引</span>
    </div>
    <section class="hero" style="padding-top:0.5rem;">
      <div class="hero-eyebrow">MONTHLY INDEX · {ym}</div>
      <h1>{cn} · 月度总索引</h1>
      <p>本月共收录 <strong>{len(items)}</strong> 期晚间日报，按日期倒序排列。亦可直接查看 GitHub 原生 Markdown 索引：<a href="{REPO_URL}/blob/main/months/{ym}.md" target="_blank" rel="noopener">months/{ym}.md</a></p>
    </section>
    <div class="month-tabs">{tabs}</div>
    <section class="issue-list">{rows}</section>
    """


def build_fables_page(issues: list[dict[str, str]]) -> str:
    fables = [it for it in issues if it["fable_title"]]
    rows = []
    for it in fables:
        d = it["date"]
        rows.append(
            f"""
            <article class="issue-row">
              <div class="issue-row-top">
                <a class="issue-date" href="{BASE_PATH}/issues/{d}/">{html.escape(it['fable_title'])}</a>
                <span class="badge">{html.escape(it['fable_field'])}</span>
              </div>
              <ul class="issue-facts">
                <li><strong>核心概念</strong>：{html.escape(it['fable_concept'])}</li>
                <li><strong>收录期号</strong>：{d} · <a href="{BASE_PATH}/issues/{d}/">阅读完整寓言与隐喻对照表 →</a></li>
              </ul>
            </article>
            """
        )
    return f"""
    <section class="hero" style="padding-top:0.5rem;">
      <div class="hero-eyebrow">GRADUATE CONCEPTS AS FABLES</div>
      <h1>📖 未知领域 · 研究生级概念寓言库</h1>
      <p>每天挑选一个“不知道的不知道”的冷门学科概念，先用零剧透的悬念寓言讲透机理，结尾再揭晓概念与隐喻对照表。</p>
    </section>
    <section class="issue-list">{"".join(rows)}</section>
    """


def build_prompts_page(issues: list[dict[str, str]]) -> str:
    rows = []
    for it in issues:
        d = it["date"]
        rows.append(
            f"""
            <article class="issue-row">
              <div class="issue-row-top">
                <a class="issue-date" href="{BASE_PATH}/issues/{d}/">{html.escape(it['prompt_name'])}</a>
                <span class="pill">{d}</span>
              </div>
              <ul class="issue-facts">
                {f'<li><strong>最佳场景</strong>：{html.escape(it["prompt_scene"])}</li>' if it["prompt_scene"] else ''}
                <li><a href="{BASE_PATH}/issues/{d}/">前往本期一键复制提示词模板 →</a></li>
              </ul>
            </article>
            """
        )
    return f"""
    <section class="hero" style="padding-top:0.5rem;">
      <div class="hero-eyebrow">HIGH-LEVERAGE PROMPTS</div>
      <h1>⚡ 科技 / 编程 · 魔力提示词库</h1>
      <p>聚焦调试、架构评审、代码库考古、单测生成与契约设计的高杠杆工程提示词，全部支持一键复制。</p>
    </section>
    <section class="issue-list">{"".join(rows)}</section>
    """


def build_issue_page(
    it: dict[str, str],
    prev_it: dict[str, str] | None,
    next_it: dict[str, str] | None,
) -> str:
    d = it["date"]
    ym = it["month"]
    article_html = md_to_html(it["body"])
    left_link = (
        f'<a class="btn" href="{BASE_PATH}/issues/{prev_it["date"]}/">← 上一期（{prev_it["date"]}）</a>'
        if prev_it
        else f'<a class="btn" href="{BASE_PATH}/months/{ym}/">← 返回 {ym} 月度索引</a>'
    )
    right_link = (
        f'<a class="btn" href="{BASE_PATH}/issues/{next_it["date"]}/">下一期（{next_it["date"]}）→</a>'
        if next_it
        else f'<a class="btn" href="{BASE_PATH}/months/{ym}/">查看 {ym} 月度索引 →</a>'
    )
    return f"""
    <div class="breadcrumb">
      <a href="{BASE_PATH}/">首页</a>
      <span>/</span>
      <a href="{BASE_PATH}/months/{ym}/">{ym} 月度索引</a>
      <span>/</span>
      <span>{d}</span>
      <span style="margin-left:auto;"><a href="{REPO_URL}/blob/main/issues/{d}.md" target="_blank" rel="noopener">Markdown 原文</a></span>
    </div>
    <article class="article">
      {article_html}
    </article>
    <nav class="pager">
      {left_link}
      <a class="btn" href="{BASE_PATH}/months/{ym}/">🗂 {ym} 月度索引</a>
      {right_link}
    </nav>
    """


def build_rss(issues: list[dict[str, str]]) -> str:
    now_rfc = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items_xml = []
    for it in issues[:20]:
        d = it["date"]
        dt = datetime.strptime(d, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        pub = dt.strftime("%a, %d %b %Y %H:%M:%S +0000")
        link = f"{SITE_URL}/issues/{d}/"
        desc = it["highlights"] or f"{it['antigravity_title']} / {it['codex_title']}"
        items_xml.append(
            f"""    <item>
      <title>{html.escape(f'信息先知 · {d} 晚间日报')}</title>
      <link>{link}</link>
      <guid>{link}</guid>
      <pubDate>{pub}</pubDate>
      <description>{html.escape(desc)}</description>
    </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>信息先知 · 晚间日报</title>
    <link>{SITE_URL}/</link>
    <description>每日 20:00 自动发布：三模型深度冷知识（Google × OpenAI × Anthropic）、未知领域概念寓言、人物雷达与魔力提示词</description>
    <language>zh-CN</language>
    <lastBuildDate>{now_rfc}</lastBuildDate>
{chr(10).join(items_xml)}
  </channel>
</rss>
"""


def write_page(rel_path: str, content: str) -> None:
    target = OUT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    issues = load_issues()
    by_month: dict[str, list[dict[str, str]]] = defaultdict(list)
    for it in issues:
        by_month[it["month"]].append(it)
    months_sorted = sorted(by_month.keys(), reverse=True)
    latest_month = months_sorted[0] if months_sorted else ""

    # Homepage
    write_page(
        "index.html",
        render_shell(
            "✦ 信息先知 · 晚间日报",
            build_home(issues, by_month),
            latest_month=latest_month,
            active_nav="home",
            wide=True,
        ),
    )

    # Monthly index pages
    for ym in months_sorted:
        write_page(
            f"months/{ym}/index.html",
            render_shell(
                f"{format_month_cn(ym)}月度总索引 · 信息先知",
                build_month_page(ym, by_month[ym], months_sorted),
                latest_month=latest_month,
                active_nav="months",
                wide=True,
            ),
        )

    # Topic pages
    write_page(
        "fables/index.html",
        render_shell(
            "研究生级概念寓言库 · 信息先知",
            build_fables_page(issues),
            latest_month=latest_month,
            active_nav="fables",
            wide=True,
        ),
    )
    write_page(
        "prompts/index.html",
        render_shell(
            "魔力提示词库 · 信息先知",
            build_prompts_page(issues),
            latest_month=latest_month,
            active_nav="prompts",
            wide=True,
        ),
    )

    # Individual issue pages (issues are newest-first, so prev chronologically is idx+1, next is idx-1)
    for idx, it in enumerate(issues):
        prev_it = issues[idx + 1] if idx + 1 < len(issues) else None
        next_it = issues[idx - 1] if idx - 1 >= 0 else None
        write_page(
            f"issues/{it['date']}/index.html",
            render_shell(
                f"{it['date']} 晚间日报 · 信息先知",
                build_issue_page(it, prev_it, next_it),
                latest_month=latest_month,
                active_nav="",
                wide=False,
                katex=True,
            ),
        )

    # RSS Feed
    write_page("feed.xml", build_rss(issues))
    print(f"Built site into {OUT} with {len(issues)} issues and {len(months_sorted)} monthly indexes.")


if __name__ == "__main__":
    main()
