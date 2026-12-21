#!/usr/bin/env python3
"""Fetch recent high-value posts (with photos/thumbnails) for an X/Twitter handle
using the public, key-free FxTwitter API v2 (`https://api.fxtwitter.com`).

Uses Python standard library only (zero external dependencies).

Examples:
  python3 scripts/fetch_x_posts.py GergelyOrosz --check-only
  python3 scripts/fetch_x_posts.py GergelyOrosz --date 2026-12-19 --limit 5 --download
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
USER_AGENT = "info-oracle/1.0 (+https://xiaobaiworld.github.io/info-oracle/)"
FX_API_BASE = "https://api.fxtwitter.com/2/profile"
MAX_IMAGE_BYTES = 8 * 1024 * 1024  # 8 MB safety cap per image


def _http_get(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_media_timeline(handle: str, max_pages: int = 2) -> list[dict[str, Any]]:
    """Fetch paginated media timeline posts from FxTwitter API v2."""
    clean_handle = handle.lstrip("@").strip()
    seen_ids: set[str] = set()
    posts: list[dict[str, Any]] = []
    cursor: str | None = None

    for _ in range(max_pages):
        url = f"{FX_API_BASE}/{urllib.parse.quote(clean_handle)}/media"
        if cursor:
            url += f"?cursor={urllib.parse.quote(cursor)}"
        try:
            raw = _http_get(url, timeout=15)
            data = json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if posts:
                break
            raise RuntimeError(f"FxTwitter HTTP {exc.code} for @{clean_handle}: {url}") from exc
        except Exception as exc:
            if posts:
                break
            raise RuntimeError(f"FxTwitter fetch error for @{clean_handle}: {exc}") from exc

        results = data.get("results") or []
        added = 0
        for item in results:
            tid = str(item.get("id") or "")
            if not tid or tid in seen_ids:
                continue
            seen_ids.add(tid)
            posts.append(item)
            added += 1

        next_cursor = (data.get("cursor") or {}).get("bottom")
        if not next_cursor or added == 0:
            break
        cursor = next_cursor

    return posts


def _parse_created_at(raw_dt: str) -> datetime | None:
    if not raw_dt:
        return None
    try:
        return parsedate_to_datetime(raw_dt)
    except Exception:
        return None


def extract_media_urls(post: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (photo_urls, video_thumb_urls) for a FxTwitter status object."""
    media = post.get("media") or {}
    photos: list[str] = []
    for p in media.get("photos") or []:
        u = p.get("url")
        if u:
            # Prefer `large` over `orig` when pbs.twimg.com to keep repo & page fast yet sharp
            if "pbs.twimg.com/media/" in u and "name=orig" in u:
                u = u.replace("name=orig", "name=large")
            photos.append(u)
    video_thumbs: list[str] = []
    for v in media.get("videos") or []:
        u = v.get("thumbnail_url")
        if u:
            video_thumbs.append(u)
    return photos, video_thumbs


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def select_valuable_posts(
    posts: list[dict[str, Any]],
    handle: str,
    limit: int = 5,
    include_replies: bool = False,
) -> list[dict[str, Any]]:
    """Filter and pick the most valuable recent posts (preferring original posts with real photos & substantive text)."""
    clean_handle = handle.lstrip("@").strip().lower()
    candidates: list[dict[str, Any]] = []

    for idx, p in enumerate(posts):
        reply_info = p.get("replying_to")
        is_reply_to_other = False
        if isinstance(reply_info, dict):
            target = (reply_info.get("screen_name") or "").lower()
            is_reply_to_other = bool(target and target != clean_handle)
        elif isinstance(reply_info, str) and reply_info.strip():
            is_reply_to_other = reply_info.strip().lower() != clean_handle

        if is_reply_to_other and not include_replies:
            continue

        text = _clean_text(p.get("text") or "")
        photos, video_thumbs = extract_media_urls(p)
        images = photos if photos else video_thumbs[:1]

        # Skip empty/trivial noise unless we are short on candidates
        if len(text) < 12 and not images:
            continue

        dt = _parse_created_at(p.get("created_at") or "")
        likes = int(p.get("likes") or 0)
        reposts = int(p.get("reposts") or 0)
        views = int(p.get("views") or 0)

        # Quality score balancing recency (rank index), photos, text depth, and engagement
        recency_bonus = max(0, 30 - idx * 2)
        photo_bonus = 25 if photos else (10 if video_thumbs else 0)
        text_bonus = min(25, len(text) // 12)
        engagement_bonus = min(30, (likes // 25) + (reposts // 5))
        score = recency_bonus + photo_bonus + text_bonus + engagement_bonus

        candidates.append(
            {
                "id": str(p.get("id") or ""),
                "url": p.get("url") or f"https://x.com/{handle.lstrip('@')}/status/{p.get('id')}",
                "created_at": p.get("created_at") or "",
                "date_iso": dt.strftime("%Y-%m-%d") if dt else "",
                "text": (p.get("text") or "").strip(),
                "likes": likes,
                "reposts": reposts,
                "views": views,
                "photos": photos,
                "video_thumbs": video_thumbs,
                "selected_images": images[:2],  # cap at 2 images per tweet card for clean newspaper layout
                "has_video": bool(video_thumbs),
                "score": score,
                "timeline_rank": idx,
            }
        )

    # Sort primarily by score, then keep final top `limit` ordered newest-first
    top = sorted(candidates, key=lambda x: x["score"], reverse=True)[:limit]
    top.sort(key=lambda x: x["timeline_rank"])
    return top


def _detect_ext(url: str, data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    m = re.search(r"\.(jpg|jpeg|png|webp|gif)(?:$|\?)", url, re.I)
    if m:
        ext = m.group(1).lower()
        return "jpg" if ext == "jpeg" else ext
    return "jpg"


def download_images(
    selected: list[dict[str, Any]],
    date_str: str,
    base_path: str = "/info-oracle",
) -> list[dict[str, Any]]:
    """Download selected tweet images into assets/noon/<date>/ and attach local_images paths."""
    out_dir = ROOT / "assets" / "noon" / date_str
    out_dir.mkdir(parents=True, exist_ok=True)

    for p_idx, post in enumerate(selected, start=1):
        local_paths: list[str] = []
        for img_idx, img_url in enumerate(post["selected_images"], start=1):
            try:
                raw = _http_get(img_url, timeout=20)
                if not raw or len(raw) > MAX_IMAGE_BYTES:
                    continue
                ext = _detect_ext(img_url, raw)
                fname = f"tw-{p_idx}-{img_idx}.{ext}"
                target = out_dir / fname
                target.write_bytes(raw)
                local_paths.append(f"{base_path}/assets/noon/{date_str}/{fname}")
            except Exception as exc:
                print(f"[warn] failed to download {img_url}: {exc}", file=sys.stderr)
        post["local_images"] = local_paths
    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch recent X/Twitter media posts via FxTwitter API v2.")
    parser.add_argument("handle", help="X handle (with or without @)")
    parser.add_argument("--date", default="", help="Issue date YYYY-MM-DD (used for assets/noon/<date>/)")
    parser.add_argument("--limit", type=int, default=5, help="Number of posts to select (default: 5)")
    parser.add_argument("--pages", type=int, default=2, help="Max timeline pages to fetch (default: 2)")
    parser.add_argument("--download", action="store_true", help="Download selected images into assets/noon/<date>/")
    parser.add_argument("--check-only", action="store_true", help="Quick suitability check and summary")
    args = parser.parse_args()

    posts = fetch_media_timeline(args.handle, max_pages=args.pages)
    selected = select_valuable_posts(posts, args.handle, limit=args.limit)

    if args.check_only:
        with_photos = sum(1 for p in selected if p["selected_images"])
        recent_2026 = sum(1 for p in selected if p["date_iso"].startswith("2026-"))
        print(
            json.dumps(
                {
                    "handle": "@" + args.handle.lstrip("@"),
                    "fetched_total": len(posts),
                    "selected_count": len(selected),
                    "with_images": with_photos,
                    "recent_2026": recent_2026,
                    "suitable": len(selected) >= args.limit and with_photos >= 3 and recent_2026 >= 3,
                    "dates": [p["date_iso"] for p in selected],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    if args.download:
        if not args.date:
            raise SystemExit("--date YYYY-MM-DD is required when using --download")
        selected = download_images(selected, args.date)

    print(json.dumps({"handle": "@" + args.handle.lstrip("@"), "posts": selected}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
