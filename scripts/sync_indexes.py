#!/usr/bin/env python3
"""Sync monthly Markdown index files (months/YYYY-MM.md) and README.md
from both evening issues (issues/*.md) and noon whitepaper issues (noon/*.md).

Uses Python standard library only so it runs anywhere with zero dependencies.
"""
from __future__ import annotations

import pathlib
import re
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
ISSUES_DIR = ROOT / "issues"
NOON_DIR = ROOT / "noon"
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
    """Load evening issues from issues/YYYY-MM-DD.md (newest first)."""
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
                "edition": "evening",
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


def load_noon_issues() -> list[dict[str, str]]:
    """Load daytime whitepaper / noon issues from noon/YYYY-MM-DD.md (newest first)."""
    issues: list[dict[str, str]] = []
    if not NOON_DIR.exists():
        return issues
    for p in sorted(NOON_DIR.glob("*.md"), reverse=True):
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", p.stem):
            continue
        text = p.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text)
        date = meta.get("date") or p.stem
        issues.append(
            {
                "edition": "noon",
                "date": date,
                "month": date[:7],
                "issue_no": meta.get("issue_no", ""),
                "highlights": meta.get("highlights", ""),
                "brief_summary": meta.get("brief_summary", ""),
                "knowledge_field": meta.get("knowledge_field", ""),
                "knowledge_title": meta.get("knowledge_title", "—"),
                "twitter_name": meta.get("twitter_name", "—"),
                "twitter_handle": meta.get("twitter_handle", ""),
                "twitter_url": meta.get("twitter_url", ""),
                "twitter_tag": meta.get("twitter_tag", ""),
                "prompt_name": meta.get("prompt_name", "—"),
                "prompt_tags": meta.get("prompt_tags", ""),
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


def write_monthly_index(
    ym: str,
    items: list[dict[str, str]],
    noon_items: list[dict[str, str]] | None = None,
) -> None:
    MONTHS_DIR.mkdir(parents=True, exist_ok=True)
    noon_list = noon_items or []
    cn = format_month_cn(ym)
    count_desc = f"晚间日报 **{len(items)}** 期"
    if noon_list:
        count_desc += f" · 每日白报（午报）**{len(noon_list)}** 期"

    lines: list[str] = [
        f"# ✦ 信息先知 · {cn}月度总索引（{ym}）",
        "",
        f"> 🌐 **网页版阅读**：[{SITE_URL}/months/{ym}/]({SITE_URL}/months/{ym}/) ｜ 共收录 {count_desc}（最新在前）",
        "",
    ]

    if noon_list:
        lines.extend(
            [
                "---",
                "",
                "## ☀ 本月每日白报（午报 · 11:30）",
                "",
                "| 日期 | 午间快讯 | 每日一知 | 推特雷达（X） | 手术刀提示词 | 阅读 |",
                "| :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for it in noon_list:
            d = it["date"]
            brief = esc(it["brief_summary"]) or "—"
            know = f"**{esc(it['knowledge_title'])}**"
            if it["knowledge_field"]:
                know += f"<br>*{esc(it['knowledge_field'])}*"
            handle = esc(it["twitter_handle"])
            if it["twitter_url"]:
                tw = f"[{esc(it['twitter_name'])} {handle}]({it['twitter_url']})"
            else:
                tw = f"{esc(it['twitter_name'])} {handle}".strip()
            if it["twitter_tag"]:
                tw += f"<br>（{esc(it['twitter_tag'])}）"
            prompt = esc(it["prompt_name"])
            if it["prompt_scene"]:
                prompt += f"<br>*{esc(it['prompt_scene'])}*"
            read_links = f"[网页]({SITE_URL}/noon/{d}/) · [MD](../noon/{d}.md)"
            lines.append(f"| **{d}** | {brief} | {know} | {tw} | {prompt} | {read_links} |")
        lines.append("")

    if items:
        lines.extend(
            [
                "---",
                "",
                "## ☾ 本月晚间日报（20:00）",
                "",
                "| 日期 | 三模型深度知识（Google / OpenAI / Anthropic） | 未知领域 · 概念寓言 | 有趣人物 | 魔力提示词 | 阅读 |",
                "| :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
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

    lines.extend(["", "---", "", "## 本月提示词速查（白报 + 晚报）", ""])
    combined_prompts = [
        (it["date"], "☀ 白报", it["prompt_name"], it["prompt_scene"], f"{SITE_URL}/noon/{it['date']}/", f"../noon/{it['date']}.md")
        for it in noon_list
    ] + [
        (it["date"], "☾ 晚报", it["prompt_name"], it["prompt_scene"], f"{SITE_URL}/issues/{it['date']}/", f"../issues/{it['date']}.md")
        for it in items
    ]
    combined_prompts.sort(key=lambda x: (x[0], 1 if "晚报" in x[1] else 0), reverse=True)
    for d, badge, pname, pscene, web_url, md_path in combined_prompts:
        scene = f" — {pscene}" if pscene else ""
        lines.append(f"- **{d}** [{badge}] · **{pname}**{scene} · [网页]({web_url}) / [MD]({md_path})")

    lines.extend(["", "---", "", f"← [返回总索引首页](../README.md) ｜ [在线杂志站]({SITE_URL}/) ｜ [每日白报频道]({SITE_URL}/noon/)", ""])
    (MONTHS_DIR / f"{ym}.md").write_text("\n".join(lines), encoding="utf-8")


def write_readme(
    issues: list[dict[str, str]],
    by_month: dict[str, list[dict[str, str]]],
    noon_issues: list[dict[str, str]] | None = None,
    noon_by_month: dict[str, list[dict[str, str]]] | None = None,
) -> None:
    noon_list = noon_issues or []
    noon_months = noon_by_month or {}
    latest_evening = issues[0] if issues else None
    latest_noon = noon_list[0] if noon_list else None
    months_sorted = sorted(set(by_month.keys()) | set(noon_months.keys()), reverse=True)

    lines: list[str] = [
        "# ✦ 信息先知 · 双刊日报（每日白报 × 晚间日报）",
        "",
        "> **一午一晚、双刊联动**：每天 **11:30** 发布「☀ 每日白报（午报）」（科技/AI 快讯 · 冷门高密度新知 · 推特活跃博主雷达 · 手术刀提示词）；每天 **20:00** 发布「☾ 晚间日报」（三模型深度冷知识 · 研究生级概念寓言 · 全球有趣人物 · 魔力提示词）。",
        "",
        f"🌐 **在线双刊主站**：**[{SITE_URL}/]({SITE_URL}/)** ｜ ☀ **每日白报频道**：[{SITE_URL}/noon/]({SITE_URL}/noon/) ｜ 📡 **总 RSS**：[{SITE_URL}/feed.xml]({SITE_URL}/feed.xml) ｜ 📡 **白报 RSS**：[{SITE_URL}/noon/feed.xml]({SITE_URL}/noon/feed.xml)",
        "",
        "---",
        "",
    ]

    if latest_noon:
        d = latest_noon["date"]
        ym = latest_noon["month"]
        lines.extend(
            [
                "## ☀ 最新一期 · 每日白报（午报 11:30）",
                "",
                f"- **日期**：**{d}**（第 {latest_noon['issue_no'] or '?'} 期）",
                f"- **本期看点**：{latest_noon['highlights']}",
                f"- **直达链接**：[在线阅读白报全文]({SITE_URL}/noon/{d}/) ｜ [Markdown 原文](noon/{d}.md) ｜ [全部白报]({SITE_URL}/noon/)",
                "",
                "---",
                "",
            ]
        )

    if latest_evening:
        d = latest_evening["date"]
        ym = latest_evening["month"]
        lines.extend(
            [
                "## ☾ 最新一期 · 晚间日报（20:00）",
                "",
                f"- **日期**：**{d}**（第 {latest_evening['issue_no'] or '?'} 期）",
                f"- **本期看点**：{latest_evening['highlights']}",
                f"- **直达链接**：[在线阅读晚报全文]({SITE_URL}/issues/{d}/) ｜ [Markdown 原文](issues/{d}.md) ｜ [本月索引（{ym}）]({SITE_URL}/months/{ym}/)",
                "",
                "---",
                "",
            ]
        )

    lines.extend(
        [
            "## 按月归档索引（每月一个独立索引文件）",
            "",
            "| 月份 | 每日白报（午报） | 晚间日报 | 网页版月度索引 | Markdown 月度索引文件 |",
            "| :--- | :---: | :---: | :--- | :--- |",
        ]
    )
    for ym in months_sorted:
        cn = format_month_cn(ym)
        e_count = len(by_month.get(ym, []))
        n_count = len(noon_months.get(ym, []))
        lines.append(
            f"| **{cn}（{ym}）** | {n_count} 期 | {e_count} 期 | [打开网页索引]({SITE_URL}/months/{ym}/) | [months/{ym}.md](months/{ym}.md) |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 专题直达",
            "",
            f"- ☀ [每日白报（午报）频道]({SITE_URL}/noon/)",
            f"- 𝕏 [推特（X）活跃博主雷达库]({SITE_URL}/twitter/)",
            f"- 📖 [研究生级概念寓言库]({SITE_URL}/fables/)",
            f"- ⚡ [高杠杆提示词库（白报 + 晚报）]({SITE_URL}/prompts/)",
            f"- 📡 [总 RSS 订阅源]({SITE_URL}/feed.xml) ｜ [每日白报专属 RSS]({SITE_URL}/noon/feed.xml)",
            "",
        ]
    )
    (ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    issues = load_issues()
    noon_issues = load_noon_issues()

    by_month: dict[str, list[dict[str, str]]] = defaultdict(list)
    for it in issues:
        by_month[it["month"]].append(it)

    noon_by_month: dict[str, list[dict[str, str]]] = defaultdict(list)
    for it in noon_issues:
        noon_by_month[it["month"]].append(it)

    all_months = sorted(set(by_month.keys()) | set(noon_by_month.keys()), reverse=True)
    for ym in all_months:
        write_monthly_index(ym, by_month.get(ym, []), noon_by_month.get(ym, []))
    write_readme(issues, by_month, noon_issues, noon_by_month)
    print(
        f"Synced {len(issues)} evening issue(s) and {len(noon_issues)} noon issue(s) across {len(all_months)} month(s)."
    )


if __name__ == "__main__":
    main()
