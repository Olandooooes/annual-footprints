#!/usr/bin/env python3
"""Import and filter personal WeChat Moments from local offline exports.

Supports:
1. agent-wechat offline HTML timeline (moments/index.html)
2. weflow-cli / generic JSON or JSONL Moments exports
3. Optional macOS offline Vision OCR on user-selected Moments screenshots or scroll video (.mov/.mp4)

Strictly read-only and offline: never extracts database keys, never modifies WeChat,
never makes network requests, and strips third-party likes/comments by default.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import html.parser
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_EXTS = {".mov", ".mp4", ".m4v"}
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img",
    "input", "link", "meta", "param", "source", "track", "wbr",
}


def _clean_rel_media(raw_src: str, base_dir: Path | None) -> dict[str, Any] | None:
    src = (raw_src or "").strip()
    if not src or src.startswith(("http://", "https://", "data:", "javascript:")):
        return None
    rel = Path(src)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    exists = False
    if base_dir is not None:
        try:
            root = base_dir.resolve(strict=True)
            resolved = (root / rel).resolve()
            exists = resolved.is_relative_to(root) and resolved.is_file()
        except OSError:
            exists = False
    return {"path": rel.as_posix(), "exists": exists}


class _AgentWeChatHTMLParser(html.parser.HTMLParser):
    """Parse agent-wechat moments_html.py output while ignoring .likes and .cmts."""

    def __init__(self, base_dir: Path | None = None):
        super().__init__(convert_charrefs=True)
        self.base_dir = base_dir
        self.notice_lines: list[str] = []
        self.posts: list[dict[str, Any]] = []

        self._stack: list[tuple[str, set[str], dict[str, str]]] = []
        self._in_notice = 0
        self._notice_buf: list[str] = []

        self._post_depth = 0
        self._cur: dict[str, Any] | None = None
        self._skip_depth = 0
        self._field: str | None = None
        self._field_depth = 0
        self._buf: list[str] = []
        self._link_href: str = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        classes = set(attr_map.get("class", "").split())

        if self._in_notice and tag == "br":
            self._notice_buf.append("\n")
            return

        if tag in ("img", "video") and self._cur and not self._skip_depth and any("media" in c for _, c, _ in self._stack):
            m = _clean_rel_media(attr_map.get("src", ""), self.base_dir)
            if m:
                m["kind"] = "video" if tag == "video" else "image"
                self._cur["media"].append(m)
            if tag in VOID_TAGS:
                return

        if tag in VOID_TAGS:
            return

        self._stack.append((tag, classes, attr_map))
        depth = len(self._stack)

        if tag == "div" and "notice" in classes and self._in_notice == 0:
            self._in_notice = depth
            self._notice_buf = []
            return
        if self._in_notice:
            return

        if tag == "div" and "post" in classes and self._post_depth == 0:
            if "empty" in classes:
                return
            self._post_depth = depth
            self._cur = {
                "author": "",
                "when": "",
                "text": "",
                "media": [],
                " placeholders": 0,
                "link": None,
                "finder": None,
            }
            return

        if not self._cur:
            return

        if self._skip_depth:
            return

        # Privacy boundary: skip third-party likes and comments blocks completely.
        if tag == "div" and ("likes" in classes or "cmts" in classes):
            self._skip_depth = depth
            return

        if self._field is None:
            if tag == "span" and "who" in classes:
                self._field, self._field_depth, self._buf = "author", depth, []
            elif tag == "span" and "when" in classes:
                self._field, self._field_depth, self._buf = "when", depth, []
            elif tag == "div" and "text" in classes:
                self._field, self._field_depth, self._buf = "text", depth, []
            elif tag == "div" and "finder" in classes:
                self._field, self._field_depth, self._buf = "finder_name", depth, []
            elif tag == "div" and "fdesc" in classes:
                self._field, self._field_depth, self._buf = "finder_desc", depth, []
            elif tag == "div" and "ph" in classes:
                self._cur[" placeholders"] += 1
            elif tag == "div" and "link" in classes:
                self._field, self._field_depth, self._buf = "link_box", depth, []
                self._link_href = ""

        if self._field == "link_box" and tag == "a":
            self._link_href = attr_map.get("href", "")
            self._field = "link_title"
            self._field_depth = depth
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_notice:
            self._notice_buf.append(data)
            return
        if self._cur and not self._skip_depth and self._field in (
            "author",
            "when",
            "text",
            "finder_name",
            "finder_desc",
            "link_title",
        ):
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self._stack:
            return
        depth = len(self._stack)

        if self._in_notice == depth:
            raw = "".join(self._notice_buf)
            self.notice_lines = [line.strip() for line in raw.splitlines() if line.strip()]
            self._in_notice = 0
        elif self._skip_depth == depth:
            self._skip_depth = 0
        elif self._cur and self._field and self._field_depth == depth:
            val = "".join(self._buf).strip()
            if self._field == "author":
                self._cur["author"] = val
            elif self._field == "when":
                self._cur["when"] = val
            elif self._field == "text":
                self._cur["text"] = val
            elif self._field == "finder_name":
                self._cur["finder"] = {"title": val, "desc": ""}
            elif self._field == "finder_desc":
                if self._cur["finder"] is None:
                    self._cur["finder"] = {"title": "", "desc": val}
                else:
                    self._cur["finder"]["desc"] = val
            elif self._field == "link_title":
                self._cur["link"] = {"title": val, "url": self._link_href}
            self._field = None
            self._field_depth = 0
            self._buf = []
        elif self._cur and self._post_depth == depth:
            post = {
                "author": self._cur["author"],
                "when": self._cur["when"],
                "text": self._cur["text"],
                "media": self._cur["media"],
                "unfetched_media_count": self._cur[" placeholders"],
                "link": self._cur["link"],
                "finder": self._cur["finder"],
            }
            self.posts.append(post)
            self._cur = None
            self._post_depth = 0

        self._stack.pop()


def _parse_datetime(raw: Any, tz_name: str) -> tuple[int | None, str, str]:
    """Return (year_or_None, normalized_date_label, precision)."""
    tz = ZoneInfo(tz_name)
    if isinstance(raw, (int, float)) and raw > 0:
        ts = float(raw) / 1000.0 if raw > 1e11 else float(raw)
        d = dt.datetime.fromtimestamp(ts, tz=tz)
        return d.year, d.strftime("%Y-%m-%d %H:%M"), "minute"
    if isinstance(raw, str):
        s = raw.strip()
        if not s:
            return None, "", "unknown"
        if s.isdecimal():
            val = int(s)
            if val > 10000000:
                ts = val / 1000.0 if val > 1e11 else float(val)
                d = dt.datetime.fromtimestamp(ts, tz=tz)
                return d.year, d.strftime("%Y-%m-%d %H:%M"), "minute"
        m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}:\d{2})(?::\d{2})?)?", s)
        if m_iso:
            yr = int(m_iso.group(1))
            hm = m_iso.group(4)
            label = f"{m_iso.group(1)}-{m_iso.group(2)}-{m_iso.group(3)}" + (f" {hm}" if hm else "")
            return yr, label, ("minute" if hm else "day")
        m_cn = re.match(r"^(\d{4})年(\d{1,2})月(\d{1,2})日", s)
        if m_cn:
            yr = int(m_cn.group(1))
            return yr, f"{yr:04d}-{int(m_cn.group(2)):02d}-{int(m_cn.group(3)):02d}", "day"
        return None, s, "partial_unverified_year"
    return None, "", "unknown"


def parse_agent_wechat_html(html_text: str, base_dir: Path | None = None) -> tuple[list[dict[str, Any]], list[str]]:
    parser = _AgentWeChatHTMLParser(base_dir=base_dir)
    parser.feed(html_text)
    return parser.posts, parser.notice_lines


def parse_json_export(payload: Any, base_dir: Path | None = None) -> tuple[list[dict[str, Any]], list[str]]:
    notices: list[str] = []
    if isinstance(payload, dict):
        if payload.get("coverage"):
            notices.append(str(payload["coverage"]))
        default_owner = str(payload.get("owner", ""))
        rows = (
            payload.get("posts")
            or payload.get("moments")
            or payload.get("timeline")
            or payload.get("items")
            or []
        )
    elif isinstance(payload, list):
        default_owner = ""
        rows = payload
    else:
        raise ValueError("JSON 导出格式无法识别，需为对象或动态数组")

    posts: list[dict[str, Any]] = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        author = str(
            r.get("author")
            or r.get("nickname")
            or r.get("username")
            or r.get("sender")
            or default_owner
            or ""
        ).strip()
        raw_time = (
            r.get("create_time")
            or r.get("createTime")
            or r.get("timestamp")
            or r.get("time")
            or r.get("when")
            or r.get("date")
            or r.get("visible_date")
            or ""
        )
        text = str(
            r.get("text")
            or r.get("content")
            or r.get("desc")
            or r.get("visible_text_fragment")
            or ""
        ).strip()
        raw_media = r.get("media") or r.get("images") or r.get("imgPaths") or []
        if isinstance(raw_media, str):
            raw_media = [x.strip() for x in re.split(r"[;,]", raw_media) if x.strip()]
        media_list = []
        if isinstance(raw_media, list):
            for m in raw_media:
                p_str = m.get("path") or m.get("local") or m.get("src") if isinstance(m, dict) else str(m)
                cleaned = _clean_rel_media(str(p_str or ""), base_dir)
                if cleaned:
                    cleaned["kind"] = m.get("kind", "image") if isinstance(m, dict) else "image"
                    media_list.append(cleaned)
        link = None
        if isinstance(r.get("link"), dict) and r["link"].get("title"):
            link = {"title": str(r["link"]["title"]), "url": str(r["link"].get("url", ""))}
        elif r.get("attachment_visible_title"):
            link = {"title": str(r["attachment_visible_title"]), "url": ""}

        # Note: r.get("comments") and r.get("likes") are intentionally discarded for privacy.
        posts.append(
            {
                "author": author,
                "raw_time": raw_time,
                "text": text,
                "media": media_list,
                "link": link,
                "finder": r.get("finder") if isinstance(r.get("finder"), dict) else None,
                "observed": str(r.get("observed", "")).strip(),
                "limits": str(r.get("limits", "")).strip(),
            }
        )
    return posts, notices


def _run_macos_vision_ocr(target: Path) -> list[dict[str, Any]]:
    """Use native macOS Swift Vision + AVFoundation offline to read Moments screenshots or scroll video."""
    swift_src = r'''
import Foundation
import Vision
import AppKit
import AVFoundation

let path = CommandLine.arguments[1]
let url = URL(fileURLWithPath: path)

func ocrImage(_ cg: CGImage, label: String) -> [String] {
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.recognitionLanguages = ["zh-Hans", "en-US"]
    req.usesLanguageCorrection = true
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([req])
    var lines: [String] = []
    let sorted = (req.results ?? []).sorted { a, b in
        if abs(a.boundingBox.midY - b.boundingBox.midY) > 0.018 {
            return a.boundingBox.midY > b.boundingBox.midY
        }
        return a.boundingBox.minX < b.boundingBox.minX
    }
    for obs in sorted {
        if let top = obs.topCandidates(1).first {
            let s = top.string.trimmingCharacters(in: .whitespacesAndNewlines)
            if !s.isEmpty { lines.append(s) }
        }
    }
    return lines
}

var frames: [[String: Any]] = []
let ext = url.pathExtension.lowercased()
if ["mov", "mp4", "m4v"].contains(ext) {
    let asset = AVURLAsset(url: url)
    let dur = CMTimeGetSeconds(asset.duration)
    let gen = AVAssetImageGenerator(asset: asset)
    gen.appliesPreferredTrackTransform = true
    gen.requestedTimeToleranceBefore = CMTime(seconds: 0.2, preferredTimescale: 600)
    gen.requestedTimeToleranceAfter = CMTime(seconds: 0.2, preferredTimescale: 600)
    var t = 0.0
    while t <= max(0.1, dur) {
        let cm = CMTime(seconds: t, preferredTimescale: 600)
        if let cg = try? gen.copyCGImage(at: cm, actualTime: nil) {
            frames.append(["source": String(format: "%.1fs", t), "lines": ocrImage(cg, label: "\(t)")])
        }
        t += 1.2
    }
} else {
    if let img = NSImage(contentsOf: url),
       let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) {
        frames.append(["source": url.lastPathComponent, "lines": ocrImage(cg, label: url.lastPathComponent)])
    }
}
let data = try! JSONSerialization.data(withJSONObject: frames, options: [])
FileHandle.standardOutput.write(data)
'''
    targets: list[Path] = []
    if target.is_dir():
        targets = [p for p in sorted(target.iterdir()) if p.suffix.lower() in (IMAGE_EXTS | VIDEO_EXTS)]
    else:
        targets = [target]

    raw_blocks: list[dict[str, Any]] = []
    for p in targets:
        res = subprocess.run(
            ["/usr/bin/swift", "-module-cache-path", "/tmp/clang-module-cache", "-e", swift_src, str(p)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            raise RuntimeError(f"macOS Vision OCR 执行失败（请在普通终端或非受限环境运行）：{res.stderr.strip()[:240]}")
        frames = json.loads(res.stdout)
        for fr in frames:
            lines = [str(x).strip() for x in fr.get("lines", []) if str(x).strip()]
            if not lines:
                continue
            joined = "\n".join(lines)
            if any(difflib.SequenceMatcher(None, joined, prev["text"]).ratio() > 0.82 for prev in raw_blocks):
                continue
            raw_blocks.append(
                {
                    "author": "",
                    "raw_time": f"画面帧 {fr.get('source', p.name)}（日期待从原文核对）",
                    "text": joined,
                    "media": [],
                    "link": None,
                    "finder": None,
                    "observed": f"从 {p.name} 离线 OCR 提取",
                    "limits": "OCR 文本仅供候选线索，入稿前需人工核对原文断句、年份与是否为本人原创。",
                }
            )
    return raw_blocks


def filter_and_structure(
    raw_posts: list[dict[str, Any]],
    notices: list[str],
    owner: str,
    aliases: list[str],
    year: int,
    tz_name: str,
) -> dict[str, Any]:
    allowed_authors = {x.strip() for x in ([owner] + aliases) if x and x.strip()}
    matched: list[dict[str, Any]] = []
    undated: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    skipped_other_author = 0
    skipped_other_year = 0

    for p in raw_posts:
        author = str(p.get("author", "")).strip()
        if allowed_authors and author and author not in allowed_authors:
            skipped_other_author += 1
            continue

        raw_time = p.get("when") if "when" in p else p.get("raw_time", "")
        yr, date_label, precision = _parse_datetime(raw_time, tz_name)
        text = str(p.get("text", "")).strip()
        observed = str(p.get("observed", "")).strip()
        link = p.get("link")
        finder = p.get("finder")
        media = p.get("media", [])

        if not text and not media and not link and not finder and not observed:
            continue

        dedup_key = (date_label, text or observed or json.dumps(link or finder or media, ensure_ascii=False))
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        entry = {
            "author": author or owner,
            "date_label": date_label,
            "date_precision": precision,
            "text": text,
            "media": media,
            "unfetched_media_count": p.get("unfetched_media_count", 0),
            "link": link,
            "finder": finder,
        }
        if observed:
            entry["observed"] = observed
        if p.get("limits"):
            entry["limits"] = p["limits"]

        if yr == year:
            matched.append(entry)
        elif yr is None:
            undated.append(entry)
        else:
            skipped_other_year += 1

    matched.sort(key=lambda x: x["date_label"])
    months_covered = sorted({m["date_label"][:7] for m in matched if len(m["date_label"]) >= 7 and m["date_label"][4] == "-"})

    return {
        "schema": "annual-footprints.moments-import.v1",
        "owner": owner,
        "target_year": year,
        "timezone": tz_name,
        "privacy_stripped_likes_and_comments": True,
        "source_notices": notices,
        "summary": {
            "total_raw_records": len(raw_posts),
            "matched_year_posts": len(matched),
            "undated_or_partial_candidates": len(undated),
            "skipped_other_authors": skipped_other_author,
            "skipped_other_years": skipped_other_year,
            "months_with_posts": months_covered,
        },
        "posts": matched,
        "undated_candidates": undated,
    }


def import_path(
    input_path: Path,
    owner: str,
    aliases: list[str] | None = None,
    year: int = 2026,
    tz_name: str = "Asia/Shanghai",
    ocr_macos: bool = False,
) -> dict[str, Any]:
    aliases = aliases or []
    if not input_path.exists():
        raise FileNotFoundError(f"输入路径不存在：{input_path}")

    if ocr_macos:
        raw_posts = _run_macos_vision_ocr(input_path)
        notices = ["本机 macOS Vision 离线 OCR 提取（零网络）；入稿前需核对年份与作者。"]
        return filter_and_structure(raw_posts, notices, owner, aliases, year, tz_name)

    target_file = input_path
    if input_path.is_dir():
        if (input_path / "index.html").is_file():
            target_file = input_path / "index.html"
        elif (input_path / "moments.json").is_file():
            target_file = input_path / "moments.json"
        else:
            raise ValueError("目录中未找到 index.html 或 moments.json；若为截图/录屏目录请显式传 --ocr-macos")

    suffix = target_file.suffix.lower()
    base_dir = target_file.parent
    if suffix in (".html", ".htm"):
        raw_posts, notices = parse_agent_wechat_html(target_file.read_text(encoding="utf-8"), base_dir=base_dir)
    elif suffix == ".json":
        payload = json.loads(target_file.read_text(encoding="utf-8"))
        raw_posts, notices = parse_json_export(payload, base_dir=base_dir)
    elif suffix == ".jsonl":
        rows = [json.loads(line) for line in target_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        raw_posts, notices = parse_json_export(rows, base_dir=base_dir)
    else:
        raise ValueError(f"不支持的文件类型：{suffix}（支持 .html / .json / .jsonl，或配合 --ocr-macos 处理截图/视频）")

    return filter_and_structure(raw_posts, notices, owner, aliases, year, tz_name)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path, help="agent-wechat 导出的 index.html、JSON 文件，或截图/录屏路径")
    ap.add_argument("--owner", required=True, help="本人微信昵称或标识（仅保留本人动态）")
    ap.add_argument("--alias", action="append", default=[], help="本人其他曾用昵称或 wxid（可多次传入）")
    ap.add_argument("--year", type=int, required=True, help="回顾年份，如 2026")
    ap.add_argument("--timezone", default="Asia/Shanghai", help="IANA 时区，默认 Asia/Shanghai")
    ap.add_argument("--ocr-macos", action="store_true", help="对本人朋友圈录屏(.mov/.mp4)或截图执行本机离线 Vision OCR")
    ap.add_argument("--output", type=Path, help="输出 JSON 路径（省略则打印到标准输出）")
    args = ap.parse_args()

    result = import_path(
        args.input,
        owner=args.owner,
        aliases=args.alias,
        year=args.year,
        tz_name=args.timezone,
        ocr_macos=args.ocr_macos,
    )
    out_text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out_text, encoding="utf-8")
        print(
            f"Imported {result['summary']['matched_year_posts']} confirmed {args.year} posts "
            f"(+{result['summary']['undated_or_partial_candidates']} undated candidates) -> {args.output}"
        )
    else:
        print(out_text, end="")


if __name__ == "__main__":
    main()
