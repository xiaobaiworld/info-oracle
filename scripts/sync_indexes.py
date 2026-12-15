#!/usr/bin/env python3
"""Sync monthly Markdown index files (months/YYYY-MM.md) and README.md from issues/*.md.

Uses Python standard library only so it runs anywhere with zero dependencies.
"""
from __future__ import annotations

import pathlib
import re
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
ISSUES_DIR = ROOT / "issues"
MONTHS_DIR = ROOT / "months"
SITE_URL = "https://xiaobaiworld.github.io/info-oracle"
REPO_URL = "https://github.com/xiaobaiworld/info-oracle"


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse simple flat YAML frontmatter (key: value) at top of Markdown."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw = text[4:end]
    body = text[end + 5 :].lstrip("\n")
    meta: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if len(v) >= 2 and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
            v = v[1:-1]
        meta[k.strip()] = v
    return meta, body


def load_issues() -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    if not ISSUES_DIR.exists():
        return issues
    for p in sorted(ISSUES_DIR.glob("*.md"), reverse=True):
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", p.stem):
            continue
        text = p.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text)
        date = meta.get("date") or p.stem
        issues.append(
            {
                "date": date,
                "month": date[:7],
                "issue_no": meta.get("issue_no", ""),
                "highlights": meta.get("highlights", ""),
                "codex_title": meta.get("codex_title", "—"),
                "antigravity_title": meta.get("antigravity_title", "—"),
                "claude_title": meta.get("claude_title", ""),
                "fable_title": meta.get("fable_title", ""),
                "fable_field": meta.get("fable_field", ""),
                "fable_concept": meta.get("fable_concept", ""),
                "person_name": meta.get("person_name", "—"),
                "person_url": meta.get("person_url", ""),
                "person_tag": meta.get("person_tag", ""),
                "prompt_name": meta.get("prompt_name", "—"),
                "prompt_scene": meta.get("prompt_scene", ""),
                "filename": p.name,
                "body": body,
            }
        )
    issues.sort(key=lambda x: x["date"], reverse=True)
    return issues


def esc(cell: str) -> str:
    return cell.replace("|", "\\|").replace("\n", " ").strip()


def format_month_cn(ym: str) -> str:
    y, m = ym.split("-")
    return f"{y} 年 {int(m)} 月"


def write_monthly_index(ym: str, items: list[dict[str, str]]) -> None:
    MONTHS_DIR.mkdir(parents=True, exist_ok=True)
    cn = format_month_cn(ym)
    lines: list[str] = [
        f"# ✦ 信息先知 · {cn}月度总索引（{ym}）",
        "",
        f"> 🌐 **网页版阅读**：[{SITE_URL}/months/{ym}/]({SITE_URL}/months/{ym}/) ｜ 共收录 **{len(items)}** 期晚间日报（最新在前）",
        "",
        "---",
        "",
        "## 本月目录",
        "",
        "| 日期 | 三模型深度知识（Google / OpenAI / Anthropic） | 未知领域 · 概念寓言 | 有趣人物 | 魔力提示词 | 阅读 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for it in items:
        d = it["date"]
        know_parts = [f"**Google**：{esc(it['antigravity_title'])}", f"**OpenAI**：{esc(it['codex_title'])}"]
        if it["claude_title"]:
            know_parts.append(f"**Anthropic**：{esc(it['claude_title'])}")
        know = "<br>".join(know_parts)
        if it["fable_title"]:
            fable = f"**{esc(it['fable_title'])}**<br>*{esc(it['fable_field'])}*：{esc(it['fable_concept'])}"
        else:
            fable = "—"
        if it["person_url"]:
            person = f"[{esc(it['person_name'])}]({it['person_url']})"
        else:
            person = esc(it["person_name"])
        if it["person_tag"]:
            person += f"<br>（{esc(it['person_tag'])}）"
        prompt = esc(it["prompt_name"])
        if it["prompt_scene"]:
            prompt += f"<br>*{esc(it['prompt_scene'])}*"
        read_links = f"[网页]({SITE_URL}/issues/{d}/) · [MD](../issues/{d}.md)"
        lines.append(f"| **{d}** | {know} | {fable} | {person} | {prompt} | {read_links} |")

    fables = [it for it in items if it["fable_title"]]
    if fables:
        lines.extend(["", "---", "", "## 本月概念寓言速查", ""])
        for it in fables:
            d = it["date"]
            lines.append(
                f"- **{d}** · {it['fable_title']} → **{it['fable_concept']}**（{it['fable_field']}） · [网页]({SITE_URL}/issues/{d}/) / [MD](../issues/{d}.md)"
            )

    lines.extend(["", "---", "", "## 本月魔力提示词速查", ""])
    for it in items:
        d = it["date"]
        scene = f" — {it['prompt_scene']}" if it["prompt_scene"] else ""
        lines.append(
            f"- **{d}** · **{it['prompt_name']}**{scene} · [网页]({SITE_URL}/issues/{d}/) / [MD](../issues/{d}.md)"
        )

    lines.extend(["", "---", "", f"← [返回总索引首页](../README.md) ｜ [在线杂志站]({SITE_URL}/)", ""])
    (MONTHS_DIR / f"{ym}.md").write_text("\n".join(lines), encoding="utf-8")


def write_readme(issues: list[dict[str, str]], by_month: dict[str, list[dict[str, str]]]) -> None:
    latest = issues[0] if issues else None
    months_sorted = sorted(by_month.keys(), reverse=True)
    lines: list[str] = [
        "# ✦ 信息先知 · 晚间日报",
        "",
        "> 每天 **20:00（北京时间）** 自动发布：三模型深度冷知识（Google Antigravity × OpenAI Codex × Anthropic Claude Opus）· 未知领域研究生级概念寓言 · 全球有趣人物雷达 · 科技/编程魔力提示词。",
        "",
        f"🌐 **在线杂志网页版**：**[{SITE_URL}/]({SITE_URL}/)** ｜ 📡 **RSS 订阅**：[{SITE_URL}/feed.xml]({SITE_URL}/feed.xml)",
        "",
        "---",
        "",
    ]
    if latest:
        d = latest["date"]
        ym = latest["month"]
        lines.extend(
            [
                "## 最新一期",
                "",
                f"- **日期**：**{d}**（第 {latest['issue_no'] or '?'} 期）",
                f"- **本期看点**：{latest['highlights']}",
                f"- **直达链接**：[在线阅读全文]({SITE_URL}/issues/{d}/) ｜ [Markdown 原文](issues/{d}.md) ｜ [本月索引（{ym}）]({SITE_URL}/months/{ym}/)",
                "",
                "---",
                "",
            ]
        )

    lines.extend(
        [
            "## 按月归档索引（每月一个独立索引文件）",
            "",
            "| 月份 | 收录期数 | 网页版月度索引 | Markdown 月度索引文件 |",
            "| :--- | :---: | :--- | :--- |",
        ]
    )
    for ym in months_sorted:
        cn = format_month_cn(ym)
        count = len(by_month[ym])
        lines.append(
            f"| **{cn}（{ym}）** | {count} 期 | [打开网页索引]({SITE_URL}/months/{ym}/) | [months/{ym}.md](months/{ym}.md) |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 专题直达",
            "",
            f"- 📖 [研究生级概念寓言库]({SITE_URL}/fables/)",
            f"- ⚡ [科技 / 编程魔力提示词库]({SITE_URL}/prompts/)",
            f"- 📡 [RSS 订阅源]({SITE_URL}/feed.xml)",
            "",
        ]
    )
    (ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    issues = load_issues()
    by_month: dict[str, list[dict[str, str]]] = defaultdict(list)
    for it in issues:
        by_month[it["month"]].append(it)
    for ym, items in by_month.items():
        write_monthly_index(ym, items)
    write_readme(issues, by_month)
    print(f"Synced {len(issues)} issues across {len(by_month)} month(s).")


if __name__ == "__main__":
    main()
