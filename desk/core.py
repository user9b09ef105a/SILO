#!/usr/bin/env python3
"""Filesystem/content engine for SILO Desk.

This module has no HTTP server. Django owns the web/API layer; Celery owns background
work; the Windows host agent remains the only bridge for protected Git/GitHub actions.
"""
from __future__ import annotations

import json
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(os.environ.get("SILO_REPO", "/workspace")).resolve()
HOST = os.environ.get("SILO_DESK_HOST", "0.0.0.0")
PORT = int(os.environ.get("SILO_DESK_PORT", "8787"))
PREVIEW_ORIGIN = os.environ.get("SILO_PREVIEW_ORIGIN", "http://127.0.0.1:4000").rstrip("/")
PREVIEW_INTERNAL_ORIGIN = os.environ.get("SILO_PREVIEW_INTERNAL_ORIGIN", "http://preview:4000").rstrip("/")
BASEURL = os.environ.get("SILO_PREVIEW_BASEURL", "/SILO").strip()
if BASEURL and not BASEURL.startswith("/"):
    BASEURL = "/" + BASEURL
BASEURL = BASEURL.rstrip("/")
MAX_UPLOAD_BYTES = int(os.environ.get("SILO_DESK_MAX_UPLOAD_BYTES", str(50 * 1024 * 1024)))
MAX_JSON_BYTES = 4 * 1024 * 1024

APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"
DEFAULT_DATA_ROOT = REPO / ".silo" / "desk-runtime"
DATA_ROOT = Path(os.environ.get("SILO_DESK_DATA_ROOT", str(DEFAULT_DATA_ROOT))).resolve()
SESSION_ROOT = DATA_ROOT / "sessions"
SNAPSHOT_ROOT = DATA_ROOT / "snapshots"
LEGACY_SESSION_ROOT = REPO / ".silo" / "desk" / "sessions"
PREVIEW_MEDIA_ROOT = REPO / "assets" / "silo-desk-preview"
POSTS_ROOT = REPO / "_posts"
DRAFTS_ROOT = REPO / "_drafts"
PUBLIC_MEDIA_ROOT = REPO / "assets" / "media" / "content"

for d in (SESSION_ROOT, SNAPSHOT_ROOT, PREVIEW_MEDIA_ROOT, POSTS_ROOT, DRAFTS_ROOT, PUBLIC_MEDIA_ROOT):
    d.mkdir(parents=True, exist_ok=True)

# One-time compatibility migration from v1.7 repository-local sessions.
# Normal Docker operation stores sessions in the isolated /desk-data volume.
try:
    if LEGACY_SESSION_ROOT.exists() and not any(SESSION_ROOT.iterdir()):
        for legacy in LEGACY_SESSION_ROOT.iterdir():
            if legacy.is_dir():
                shutil.copytree(legacy, SESSION_ROOT / legacy.name, dirs_exist_ok=True)
except Exception:
    pass

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PATH_RE = re.compile(r"^[a-z0-9][a-z0-9-]*(/[a-z0-9][a-z0-9-]*)*$")
SAFE_FILE_RE = re.compile(r"[^A-Za-z0-9._-]+")
YOUTUBE_PATTERNS = [
    re.compile(r"youtu\.be/([A-Za-z0-9_-]{6,})", re.I),
    re.compile(r"[?&]v=([A-Za-z0-9_-]{6,})", re.I),
    re.compile(r"youtube\.com/(?:shorts|embed)/([A-Za-z0-9_-]{6,})", re.I),
]
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".svg"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".opus"}
VIDEO_EXT = {".mp4", ".webm", ".mov", ".m4v", ".ogv"}
DOCUMENT_EXT = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".ods", ".odp", ".txt", ".md", ".csv"}
KNOWN_FRONT = {
    "layout", "title", "date", "kind", "lang", "domain", "nature", "media_type",
    "content_id", "taxonomy_path", "parent_id", "related_ids", "series", "series_order",
    "translation_key", "tags", "summary", "featured", "image", "image_alt",
    "desk_managed", "desk_draft", "desk_media_manifest", "permalink", "robots", "silo_desk_preview", "seo_title", "seo_description"
}
MEDIA_BEGIN = "<!-- SILO-DESK-MEDIA:BEGIN -->"
MEDIA_END = "<!-- SILO-DESK-MEDIA:END -->"


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_id(value: str, field: str = "id", allow_blank: bool = True) -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9-]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    if not value and not allow_blank:
        raise ValueError(f"{field} is required and must contain ASCII letters/numbers.")
    if value and not ID_RE.match(value):
        raise ValueError(f"Invalid {field}: {value}")
    return value


def normalize_path(value: str, fallback: str = "general") -> str:
    raw = (value or "").replace("\\", "/").strip(" /")
    parts = [normalize_id(p, "taxonomy path segment", False) for p in raw.split("/") if p.strip()]
    out = "/".join(parts)
    return out or normalize_id(fallback, "domain", False)


def slugify(value: str, fallback: str = "entry") -> str:
    out = normalize_id(value, "slug", True)
    if out:
        return out
    # Persian/Unicode-only titles still need a stable ASCII file/URL identity.
    seed = (value or "").strip() or utc_iso()
    digest = hashlib.sha1(seed.encode("utf-8")).hexdigest()[:10]
    return f"{fallback}-{digest}"


def yaml_q(value: str) -> str:
    return json.dumps(value or "", ensure_ascii=False)


def parse_yamlish(value: str):
    value = value.strip()
    if not value:
        return ""
    if value in ("true", "false"):
        return value == "true"
    if re.fullmatch(r"-?\d+", value):
        try:
            return int(value)
        except ValueError:
            pass
    if value[:1] in ('"', "["):
        try:
            return json.loads(value)
        except Exception:
            pass
    if (value.startswith("'") and value.endswith("'")) or (value.startswith('"') and value.endswith('"')):
        return value[1:-1]
    return value


def split_frontmatter(text: str):
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return {}, [], text
    marker = text.find("\n---\n", 4)
    if marker < 0:
        return {}, [], text
    raw = text[4:marker]
    body = text[marker + 5:]
    meta = {}
    unknown = []
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            unknown.append(line)
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        meta[key] = parse_yamlish(val)
        if key not in KNOWN_FRONT:
            unknown.append(line)
    return meta, unknown, body


def strip_managed_media(body: str) -> str:
    pattern = re.compile(r"\n?" + re.escape(MEDIA_BEGIN) + r".*?" + re.escape(MEDIA_END) + r"\n?", re.S)
    return pattern.sub("\n", body).strip()


def is_external(value: str) -> bool:
    return bool(re.match(r"^(?i:https?:)?//", value or ""))


def youtube_embed(url: str) -> str | None:
    for pat in YOUTUBE_PATTERNS:
        m = pat.search(url or "")
        if m:
            return f"https://www.youtube-nocookie.com/embed/{m.group(1)}"
    return None


def media_kind(value: str, fallback: str = "link") -> str:
    if youtube_embed(value):
        return "video"
    path = (value or "").split("?", 1)[0].split("#", 1)[0]
    ext = Path(path).suffix.lower()
    if ext in IMAGE_EXT:
        return "image"
    if ext in AUDIO_EXT:
        return "audio"
    if ext in VIDEO_EXT:
        return "video"
    if ext in DOCUMENT_EXT:
        return "document"
    return fallback if fallback in {"image", "audio", "video", "document"} else "link"


def local_liquid(path: str) -> str:
    return "{{ '" + path + "' | relative_url }}"


def media_markup(items: list[dict], title: str) -> tuple[str, str]:
    """Return (cover_path, managed_media_block).

    Local images may become the page cover. Every other media item is rendered in
    deterministic order. Optional captions are preserved as small semantic blocks.
    """
    blocks = []
    cover = ""
    html_title = (title or "SILO").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
    for item in items:
        kind = item.get("kind") or media_kind(item.get("path", ""))
        path = item.get("path", "")
        external = bool(item.get("external")) or is_external(path)
        role = str(item.get("role") or "")
        caption = str(item.get("caption") or "").strip()
        caption_html = caption.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
        if kind == "image" and not external and role == "cover" and not cover:
            cover = path
            continue
        rendered = ""
        if kind == "image":
            src = path if external else local_liquid(path)
            rendered = f'<img src="{src}" alt="{caption_html or html_title}" loading="lazy" decoding="async">'
        elif kind == "audio":
            src = path if external else local_liquid(path)
            rendered = f'<audio controls preload="metadata" src="{src}"></audio>'
        elif kind == "video":
            if external:
                yt = youtube_embed(path)
                if yt:
                    rendered = f'<div class="video-embed"><iframe src="{yt}" title="{caption_html or html_title}" loading="lazy" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe></div>'
                else:
                    rendered = f'<video controls playsinline preload="metadata" src="{path}"></video>'
            else:
                rendered = f'<video controls playsinline preload="metadata" src="{local_liquid(path)}"></video>'
        elif kind == "document":
            if external:
                rendered = f'[Open document]({path})'
            elif Path(path).suffix.lower() == ".pdf":
                src = local_liquid(path)
                rendered = f'<iframe class="document-embed" src="{src}" title="{caption_html or html_title}"></iframe>\n\n[Download document]({src})'
            else:
                rendered = f'[Download document]({local_liquid(path)})'
        else:
            rendered = f'[Open reference]({path})'
        if caption and kind in {"image", "audio", "video", "document"}:
            rendered += f'\n\n<p class="media-caption">{caption_html}</p>'
        blocks.append(rendered)
    if not blocks:
        return cover, ""
    return cover, MEDIA_BEGIN + "\n\n" + "\n\n".join(blocks) + "\n\n" + MEDIA_END


def safe_rel(path: Path) -> str:
    return path.resolve().relative_to(REPO).as_posix()


def safe_repo_path(rel: str, allowed_roots=("_posts", "_drafts")) -> Path:
    rel = (rel or "").replace("\\", "/")
    parts = rel.split("/")
    if len(parts) != 2 or parts[0] not in allowed_roots or parts[1] in ("", ".", "..") or not parts[1].endswith(".md"):
        raise ValueError("Path is outside allowed SILO content roots.")
    if parts[1].startswith("silo-desk-preview-"):
        raise ValueError("Generated previews are not editable content entries.")
    root = REPO / parts[0]
    path = root / parts[1]
    if root.is_symlink() or path.is_symlink() or path.resolve().parent != root.resolve():
        raise ValueError("Unsafe content path.")
    return path


def session_dir(session_id: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}", session_id or ""):
        raise ValueError("Invalid Desk session id.")
    return SESSION_ROOT / session_id



def _hydrate_preview_metadata(data: dict) -> dict:
    """Recover exact-preview metadata, including previews created by v1.8/v1.9.

    Older Desk versions materialized `_drafts/silo-desk-preview-<session>.md` but did
    not persist the preview URL into session.json. v1.10 treats that materialized
    preview as a first-class workspace and reconstructs its URL without rebuilding.
    """
    preview = dict(data.get("preview") or {})
    if preview.get("url"):
        return data
    sid = str(data.get("id") or "")
    if not re.fullmatch(r"[a-f0-9]{32}", sid):
        return data
    p = DRAFTS_ROOT / f"silo-desk-preview-{sid}.md"
    if not p.exists():
        return data
    try:
        meta, _, _ = split_frontmatter(p.read_text(encoding="utf-8-sig"))
        permalink = str(meta.get("permalink") or "").strip()
        if permalink:
            if not permalink.startswith("/"):
                permalink = "/" + permalink
            revision = ""
            parts = [x for x in permalink.strip("/").split("/") if x]
            if parts:
                revision = parts[-1] if parts[-1] != sid else ""
            data["preview"] = {
                "url": f"{PREVIEW_ORIGIN}{BASEURL}{permalink}",
                "path": f"{BASEURL}{permalink}",
                "revision": revision,
                "ready_at": datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat(),
                "recovered": True,
            }
    except Exception:
        pass
    return data


def load_session(session_id: str) -> dict:
    p = session_dir(session_id) / "session.json"
    if not p.exists():
        raise FileNotFoundError("Desk session not found.")
    data = json.loads(p.read_text(encoding="utf-8"))
    return _hydrate_preview_metadata(data)


def atomic_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".silo-write-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def save_session(data: dict) -> None:
    d = session_dir(data["id"])
    d.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = utc_iso()
    atomic_bytes(d / "session.json", (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def default_fields() -> dict:
    return {
        "title": "", "slug": "", "content_id": "", "lang": "en", "kind": "post",
        "domain": "general", "nature": "article", "media_type": "text", "taxonomy_path": "general",
        "parent_id": "", "related_ids": [], "series": "", "series_order": 0, "translation_key": "",
        "tags": [], "summary": "", "featured": False, "auto_cover": True,
        "permalink": "", "robots": "", "seo_title": "", "seo_description": "", "custom_frontmatter": "",
    }


def read_manifest(site_path: str) -> list[dict]:
    p = site_path_to_file(site_path)
    if not p or not p.is_file() or p.name != "media.json":
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return list(data.get("items") or [])
    except Exception:
        return []


def entry_to_session(relpath: str) -> dict:
    p = safe_repo_path(relpath)
    text = p.read_text(encoding="utf-8-sig")
    meta, unknown, body = split_frontmatter(text)
    fields = default_fields()
    map_keys = {
        "title": "title", "kind": "kind", "lang": "lang", "domain": "domain", "nature": "nature",
        "media_type": "media_type", "content_id": "content_id", "taxonomy_path": "taxonomy_path",
        "parent_id": "parent_id", "series": "series", "series_order": "series_order",
        "translation_key": "translation_key", "tags": "tags", "summary": "summary", "featured": "featured",
        "permalink": "permalink", "robots": "robots", "seo_title": "seo_title", "seo_description": "seo_description",
    }
    for k, fk in map_keys.items():
        if k in meta:
            fields[fk] = meta[k]
    fields["related_ids"] = meta.get("related_ids", []) or []
    fields["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", p.stem)
    fields["auto_cover"] = True
    fields["custom_frontmatter"] = "\n".join(unknown).strip()
    manifest_path = str(meta.get("desk_media_manifest") or "")
    media = []
    for item in read_manifest(manifest_path):
        item = dict(item)
        item["id"] = item.get("id") or uuid.uuid4().hex[:12]
        item["source"] = "existing"
        item["external"] = bool(item.get("external"))
        media.append(item)
    if not media and meta.get("image"):
        img = str(meta["image"])
        media.append({"id": uuid.uuid4().hex[:12], "name": Path(img).name, "kind": "image", "path": img, "source": "existing", "external": is_external(img), "role": "cover"})
    sid = uuid.uuid4().hex
    data = {
        "id": sid,
        "created_at": utc_iso(),
        "updated_at": utc_iso(),
        "fields": fields,
        "body": strip_managed_media(body),
        "media": media,
        "target": {"relpath": safe_rel(p), "source_sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "state": "draft" if safe_rel(p).startswith("_drafts/") else "post", "date": meta.get("date", ""), "unknown_front": [], "desk_managed": bool(meta.get("desk_managed")), "existing_image": meta.get("image", ""), "existing_image_alt": meta.get("image_alt", "")},
    }
    save_session(data)
    return data


def build_front(fields: dict, body: str, media_items: list[dict], *, date_value: str, preview=False, session_id="", preview_revision="", draft=False, unknown_front=None, manifest_path="") -> str:
    title = str(fields.get("title") or "").strip()
    if not title:
        raise ValueError("Title is required.")
    lang = str(fields.get("lang") or "en").lower()
    if lang not in ("en", "fa"):
        raise ValueError("Language must be en or fa.")
    kind = normalize_id(str(fields.get("kind") or "post"), "kind", False)
    domain = normalize_id(str(fields.get("domain") or "general"), "domain", False)
    nature = normalize_id(str(fields.get("nature") or "article"), "nature", False)
    content_seed = str(fields.get("content_id") or fields.get("slug") or "").strip()
    content_id = normalize_id(content_seed, "content_id", False) if content_seed else slugify(title, "content")
    taxonomy = normalize_path(str(fields.get("taxonomy_path") or domain), domain)
    parent = normalize_id(str(fields.get("parent_id") or ""), "parent_id", True)
    series = normalize_id(str(fields.get("series") or ""), "series", True)
    translation = normalize_id(str(fields.get("translation_key") or ""), "translation_key", True)
    related = []
    for r in fields.get("related_ids") or []:
        nr = normalize_id(str(r), "related_id", True)
        if nr and nr != content_id and nr not in related:
            related.append(nr)
    tags = [str(t).strip() for t in (fields.get("tags") or []) if str(t).strip()]
    media_types = {i.get("kind") for i in media_items if i.get("kind")}
    media_type = str(fields.get("media_type") or "").lower()
    if not media_type:
        media_type = "text" if not media_items else (next(iter(media_types)) if len(media_types) == 1 else "mixed")
    if media_type not in {"text", "image", "audio", "video", "document", "link", "mixed"}:
        media_type = "mixed" if media_items else "text"
    cover, managed_block = media_markup(media_items, title)
    front = ["---", "layout: post", f"title: {yaml_q(title)}"]
    if date_value:
        front.append(f"date: {date_value}")
    front += [
        f"kind: {kind}", f"lang: {lang}", f"domain: {domain}", f"nature: {nature}", f"media_type: {media_type}",
        f"content_id: {yaml_q(content_id)}", f"taxonomy_path: {yaml_q(taxonomy)}",
    ]
    if parent:
        front.append(f"parent_id: {yaml_q(parent)}")
    if related:
        front.append("related_ids: " + json.dumps(related, ensure_ascii=False))
    if series:
        front.append(f"series: {yaml_q(series)}")
        front.append(f"series_order: {max(0, int(fields.get('series_order') or 0))}")
    if translation:
        front.append(f"translation_key: {yaml_q(translation)}")
    front.append("tags: " + json.dumps(tags, ensure_ascii=False))
    front.append(f"summary: {yaml_q(str(fields.get('summary') or '').strip())}")
    front.append("featured: " + ("true" if fields.get("featured") else "false"))
    permalink = str(fields.get("permalink") or "").strip()
    robots = str(fields.get("robots") or "").strip()
    if permalink and not preview:
        if not permalink.startswith("/"):
            permalink = "/" + permalink
        front.append(f"permalink: {yaml_q(permalink)}")
    for key, limit in (("seo_title",180),("seo_description",500)):
        value = str(fields.get(key) or '').strip()
        if len(value)>limit: raise ValueError('SEO field too long: '+key)
        if value: front.append(f"{key}: {yaml_q(value)}")
    if robots and not preview:
        front.append(f"robots: {yaml_q(robots)}")
    if cover:
        front.append(f"image: {yaml_q(cover)}")
        front.append(f"image_alt: {yaml_q(title)}")
    if preview:
        suffix = f"/{preview_revision}" if preview_revision else ""
        front += [f"permalink: /desk-preview/{session_id}{suffix}/", "robots: noindex,nofollow", "silo_desk_preview: true"]
    else:
        front.append("desk_managed: true")
        if draft:
            front.append("desk_draft: true")
        if manifest_path:
            front.append(f"desk_media_manifest: {yaml_q(manifest_path)}")
    custom_front = str(fields.get("custom_frontmatter") or "").replace("\r\n", "\n").strip()
    custom_lines = list(unknown_front or []) + (custom_front.splitlines() if custom_front else [])
    seen_custom = set()
    for line in custom_lines:
        if line.strip() == "---":
            raise ValueError("Custom front matter must not contain YAML document separators (---).")
        key = line.split(":", 1)[0].strip() if ":" in line else ""
        if key and key in KNOWN_FRONT:
            continue
        normalized = line.rstrip()
        if normalized and normalized not in seen_custom:
            front.append(normalized)
            seen_custom.add(normalized)
    front.append("---")
    rendered_body = (body or "").strip()
    if managed_block:
        rendered_body = (rendered_body + "\n\n" + managed_block).strip()
    return "\n".join(front) + "\n\n" + rendered_body + "\n"


def materialize_preview(data: dict) -> dict:
    sid = data["id"]
    pdir = PREVIEW_MEDIA_ROOT / sid
    if pdir.exists():
        shutil.rmtree(pdir)
    pdir.mkdir(parents=True, exist_ok=True)
    rendered_media = []
    explicit_cover_id = next((x.get("id") for x in (data.get("media") or []) if x.get("kind") == "image" and x.get("role") == "cover" and not x.get("external")), None)
    cover_assigned = False
    for idx, item in enumerate(data.get("media") or [], 1):
        item = dict(item)
        source = item.get("source")
        if source == "upload":
            src = session_dir(sid) / "uploads" / item["stored_name"]
            if not src.exists():
                raise ValueError(f"Uploaded media is missing: {item.get('name')}")
            ext = src.suffix.lower()
            dest_name = f"media-{idx:02d}{ext}"
            dest = pdir / dest_name
            shutil.copy2(src, dest)
            item["path"] = f"/assets/silo-desk-preview/{sid}/{dest_name}"
            item["external"] = False
        elif source == "existing":
            # Existing site path can be reused directly for preview.
            item["external"] = bool(item.get("external")) or is_external(str(item.get("path") or ""))
        else:
            item["external"] = True
        if item.get("kind") == "image" and not item.get("external") and not cover_assigned:
            should_cover = (explicit_cover_id and item.get("id") == explicit_cover_id) or (not explicit_cover_id and data.get("fields", {}).get("auto_cover", True))
            if should_cover:
                item["role"] = "cover"
                cover_assigned = True
            elif item.get("role") == "cover":
                item["role"] = ""
        rendered_media.append(item)
    now = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    rev_seed = json.dumps({"fields": data.get("fields", {}), "body": data.get("body", ""), "media": rendered_media}, ensure_ascii=False, sort_keys=True, default=str)
    revision = hashlib.sha1(rev_seed.encode("utf-8")).hexdigest()[:12]
    text = build_front(data["fields"], data.get("body", ""), rendered_media, date_value=now, preview=True, session_id=sid, preview_revision=revision, unknown_front=data.get("target", {}).get("unknown_front", []))
    draft = DRAFTS_ROOT / f"silo-desk-preview-{sid}.md"
    draft.write_text(text, encoding="utf-8")
    path = f"{BASEURL}/desk-preview/{sid}/{revision}/"
    return {"preview_url": f"{PREVIEW_ORIGIN}{path}", "preview_internal_url": f"{PREVIEW_INTERNAL_ORIGIN}{path}", "preview_path": path, "preview_revision": revision, "preview_file": safe_rel(draft), "media_count": len(rendered_media)}


def clear_preview(sid: str) -> None:
    p = DRAFTS_ROOT / f"silo-desk-preview-{sid}.md"
    if p.exists():
        p.unlink()
    d = PREVIEW_MEDIA_ROOT / sid
    if d.exists():
        shutil.rmtree(d)
    try:
        data = load_session(sid)
        if data.pop("preview", None) is not None:
            save_session(data)
    except Exception:
        pass


def site_path_to_file(site_path: str) -> Path | None:
    if not isinstance(site_path, str) or not site_path.startswith("/assets/") or "\\" in site_path:
        return None
    parts = site_path[1:].split("/")
    if any(part in ("", ".", "..") or part.startswith(".") for part in parts):
        return None
    p = REPO.joinpath(*parts)
    if p.resolve() != p or not p.resolve().is_relative_to(REPO / "assets"):
        return None
    return p


def snapshot_file(path: Path, label: str) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest = SNAPSHOT_ROOT / f"{stamp}-{slugify(label)}" / safe_rel(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)
    return dest


def execute_session(data: dict, mode: str = "post") -> dict:
    if mode not in ("post", "draft"):
        raise ValueError("Execute mode must be post or draft.")
    fields = dict(data.get("fields") or {})
    title = str(fields.get("title") or "").strip()
    if not title:
        raise ValueError("Title is required.")
    slug = slugify(str(fields.get("slug") or title), "content")
    fields["slug"] = slug
    content_id = normalize_id(str(fields.get("content_id") or slug), "content_id", False)
    fields["content_id"] = content_id
    target = data.get("target") or {}
    if target.get("state") == "post" and mode == "draft":
        raise ValueError("A publishable local post cannot be demoted with Save local draft. Edit it in place, or delete/unpublish it intentionally through the reviewed workflow.")
    old_path = None
    old_snapshot = None
    old_meta = {}
    if target.get("relpath"):
        old_path = safe_repo_path(target["relpath"])
        if not old_path.is_file():
            raise ValueError("Existing content target no longer exists.")
        current_hash = hashlib.sha256(old_path.read_bytes()).hexdigest()
        if target.get("source_sha256") and current_hash != target["source_sha256"]:
            raise ValueError("This entry changed after you opened it. Reopen it from Library before saving.")
        old_meta, _, _ = split_frontmatter(old_path.read_text(encoding="utf-8-sig"))
        actual_state = "draft" if old_path.parent == DRAFTS_ROOT else "post"
        if target.get("state") != actual_state:
            raise ValueError("Content target state changed. Reopen the entry.")
    now = datetime.now().astimezone()
    if old_path and mode == target.get("state"):
        destination = old_path
    elif mode == "draft":
        destination = DRAFTS_ROOT / f"{slug}.md"
    else:
        destination = POSTS_ROOT / f"{now.strftime('%Y-%m-%d')}-{slug}.md"
    destination = safe_repo_path(destination.relative_to(REPO).as_posix())
    if destination.exists() and destination != old_path:
        raise ValueError(f"Destination already exists: {safe_rel(destination)}")
    for folder in (POSTS_ROOT, DRAFTS_ROOT):
        for entry in folder.glob("*.md"):
            if entry == old_path or entry.name.startswith("silo-desk-preview-"):
                continue
            other, _, _ = split_frontmatter(entry.read_text(encoding="utf-8-sig"))
            if str(other.get("content_id") or "") == content_id:
                raise ValueError(f"Content ID already belongs to {safe_rel(entry)}. Choose a unique ID.")

    if mode == "draft":
        media_dir = PREVIEW_MEDIA_ROOT / "drafts" / content_id
        site_media_prefix = f"/assets/silo-desk-preview/drafts/{content_id}"
    else:
        media_dir = PUBLIC_MEDIA_ROOT / content_id
        site_media_prefix = f"/assets/media/content/{content_id}"
    if media_dir.resolve() != media_dir:
        raise ValueError("Unsafe managed media directory.")
    if media_dir.exists() and (not media_dir.is_dir() or any(media_dir.iterdir())):
        if not old_path or old_meta.get("desk_media_manifest") != site_media_prefix + "/media.json" or not old_meta.get("desk_managed"):
            raise ValueError("Media directory is already in use. Choose a different content ID or inspect the existing media.")
        if any(item.is_symlink() for item in media_dir.rglob("*")):
            raise ValueError("Unsafe managed media link.")
    # Stage in an ignored directory on the repository filesystem. Nothing public
    # is replaced until the complete attachment set and front matter validate.
    transactions = REPO / ".silo" / "desk" / "content-transactions"
    transactions.mkdir(parents=True, exist_ok=True)
    temp_root = Path(tempfile.mkdtemp(prefix="prepare-", dir=str(transactions)))
    staged_media = temp_root / "media.next"
    previous_media = temp_root / "media.previous"
    staged_media.mkdir()
    preserve_transaction = False
    try:
        cached_existing = {}
        for item in data.get("media") or []:
            if item.get("source") == "existing" and not item.get("external"):
                src = site_path_to_file(str(item.get("path") or ""))
                if src and src.is_file():
                    tmp = temp_root / (uuid.uuid4().hex + src.suffix)
                    shutil.copy2(src, tmp)
                    cached_existing[item.get("id")] = tmp

        final_media = []
        explicit_cover_id = next((x.get("id") for x in (data.get("media") or []) if x.get("kind") == "image" and x.get("role") == "cover" and not x.get("external")), None)
        cover_assigned = False
        local_index = 0
        for item in data.get("media") or []:
            out = {"id": item.get("id") or uuid.uuid4().hex[:12], "name": item.get("name") or "media", "kind": item.get("kind") or "link", "caption": str(item.get("caption") or "").strip(), "role": str(item.get("role") or "")}
            if item.get("source") == "external" or item.get("external"):
                out.update({"path": item.get("path") or item.get("url") or "", "external": True})
            else:
                local_index += 1
                if item.get("source") == "upload":
                    stored = str(item.get("stored_name") or "")
                    if Path(stored).name != stored or not stored or "\\" in stored:
                        raise ValueError("Invalid uploaded media path.")
                    src = session_dir(data["id"]) / "uploads" / stored
                    if src.is_symlink():
                        raise ValueError("Unsafe uploaded media path.")
                else:
                    src = cached_existing.get(item.get("id"))
                if not src or not Path(src).exists():
                    raise ValueError(f"Media source missing: {item.get('name')}")
                src = Path(src)
                ext = src.suffix.lower()
                is_cover = False
                if out["kind"] == "image" and not cover_assigned:
                    is_cover = bool(explicit_cover_id and out["id"] == explicit_cover_id) or bool(not explicit_cover_id and fields.get("auto_cover", True))
                name = f"cover{ext}" if is_cover else f"media-{local_index:02d}{ext}"
                shutil.copy2(src, staged_media / name)
                out.update({"path": f"{site_media_prefix}/{name}", "external": False})
                if is_cover:
                    out["role"] = "cover"
                    cover_assigned = True
                elif out.get("role") == "cover":
                    out["role"] = ""
            final_media.append(out)

        manifest = {"schema": "silo-desk-media/v1", "content_id": content_id, "items": final_media}
        manifest_file = staged_media / "media.json"
        manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest_site = f"{site_media_prefix}/media.json"

        if old_path and target.get("date"):
            date_value = str(target.get("date"))
        else:
            date_value = now.strftime("%Y-%m-%d %H:%M:%S %z")
        unknown = target.get("unknown_front", [])
        text = build_front(fields, data.get("body", ""), final_media, date_value="" if mode == "draft" else date_value, draft=(mode == "draft"), unknown_front=unknown, manifest_path=manifest_site)

        # Snapshot before swapping media and text. Validation errors above leave
        # the previous post and attachment set untouched. Restore on I/O failure.
        if old_path:
            old_snapshot = snapshot_file(old_path, content_id)
        if media_dir.exists() and old_snapshot:
            old_media_snapshot = old_snapshot.parent / (old_snapshot.stem + "-media-backup")
            shutil.copytree(media_dir, old_media_snapshot)
        media_dir.parent.mkdir(parents=True, exist_ok=True)
        swapped_old = False
        installed_new = False
        wrote_destination = False
        try:
            if media_dir.exists():
                os.replace(media_dir, previous_media)
                swapped_old = True
            os.replace(staged_media, media_dir)
            installed_new = True
            atomic_bytes(destination, text.encode("utf-8"))
            wrote_destination = True
            if old_path and old_path != destination:
                old_path.unlink()
            data["target"] = {"relpath": safe_rel(destination), "state": mode, "date": date_value if mode == "post" else "", "unknown_front": unknown, "desk_managed": True, "source_sha256": hashlib.sha256(destination.read_bytes()).hexdigest()}
            data["media"] = [{**m, "source": "existing"} for m in final_media]
            save_session(data)
        except Exception:
            try:
                if wrote_destination and old_path != destination:
                    destination.unlink(missing_ok=True)
                if old_path and old_snapshot:
                    atomic_bytes(old_path, old_snapshot.read_bytes())
                if installed_new:
                    shutil.rmtree(media_dir)
                if swapped_old:
                    os.replace(previous_media, media_dir)
            except Exception as recovery_error:
                preserve_transaction = True
                raise RuntimeError(f"Content recovery requires inspection of private transaction {temp_root}") from recovery_error
            raise
        try:
            clear_preview(data["id"])
        except OSError:
            pass  # The saved content remains valid; stale preview cleanup is separate.
        permalink = str(fields.get("permalink") or "").strip()
        if mode == "post":
            match = re.match(r"(\d{4})-(\d{2})-(\d{2})-(.+)", destination.stem)
            route = "/" + permalink.lstrip("/") if permalink else ("/" + "/".join(match.groups()) + "/" if match else "/")
        else:
            route = "/"
        return {"ok": True, "relpath": safe_rel(destination), "state": mode, "content_id": content_id,
                "url": f"{PREVIEW_ORIGIN}{BASEURL}{route}", "manifest": manifest_site}
    finally:
        if not preserve_transaction:
            shutil.rmtree(temp_root, ignore_errors=True)


def delete_entry(relpath: str) -> dict:
    p = safe_repo_path(relpath)
    if not p.is_file():
        raise FileNotFoundError("Content entry not found.")
    meta, _, _ = split_frontmatter(p.read_text(encoding="utf-8-sig"))
    snapshot = snapshot_file(p, str(meta.get("content_id") or p.stem))
    removed_media = ""
    cid = str(meta.get("content_id") or "")
    root = PUBLIC_MEDIA_ROOT if p.parent == POSTS_ROOT else PREVIEW_MEDIA_ROOT / "drafts"
    mf = site_path_to_file(str(meta.get("desk_media_manifest") or ""))
    owned = bool(meta.get("desk_managed") and ID_RE.fullmatch(cid) and mf and mf.is_file() and mf == root / cid / "media.json")
    if owned:
        # Never delete a shared media directory or the root itself.
        for folder in (POSTS_ROOT, DRAFTS_ROOT):
            for other in folder.glob("*.md"):
                if other == p or other.name.startswith("silo-desk-preview-"):
                    continue
                if str(meta.get("desk_media_manifest")).rsplit("/", 1)[0] + "/" in other.read_text(encoding="utf-8-sig"):
                    owned = False
                    break
    if owned and not any(item.is_symlink() for item in mf.parent.rglob("*")):
        backup = snapshot.parent / (snapshot.stem + "-media-backup")
        shutil.copytree(mf.parent, backup)
        # Move the directory to private staging instead of recursively deleting live media.
        transactions = REPO / ".silo" / "desk" / "content-transactions"
        transactions.mkdir(parents=True, exist_ok=True)
        temp = Path(tempfile.mkdtemp(prefix="delete-", dir=transactions))
        try:
            removed_media = safe_rel(mf.parent)
            os.replace(mf.parent, temp / "media")
            try:
                p.unlink()
            except Exception:
                os.replace(temp / "media", mf.parent)
                raise
        finally:
            # Keep recovery data if moving it back failed.
            if not p.exists() or not (temp / "media").exists():
                shutil.rmtree(temp, ignore_errors=True)
    else:
        p.unlink()
    return {"ok": True, "deleted": relpath, "snapshot": str(snapshot), "removed_media": removed_media}


def _workspace_is_visible(data: dict) -> bool:
    """Return True for a private Desk workspace that should appear in Desk views.

    Auto-created blank sessions stay invisible. A workspace becomes first-class in
    Desk when the author explicitly saves it or successfully renders an exact preview.
    Sessions targeting existing _posts/_drafts are represented by those repository
    entries instead of being duplicated as workspace rows.
    """
    if (data.get("target") or {}).get("relpath"):
        return False
    if data.get("workspace_saved_at"):
        return True
    preview = data.get("preview") or {}
    return bool(preview.get("ready_at") or preview.get("url"))


def workspace_to_entry(data: dict) -> dict:
    fields = dict(data.get("fields") or {})
    title = str(fields.get("title") or "").strip() or "Untitled workspace"
    preview = dict(data.get("preview") or {})
    return {
        "relpath": "",
        "entry_key": f"workspace:{data.get('id','')}",
        "session_id": str(data.get("id") or ""),
        "state": "workspace",
        "source": "workspace",
        "title": title,
        "has_title": bool(str(fields.get("title") or "").strip()),
        "content_id": str(fields.get("content_id") or ""),
        "kind": str(fields.get("kind") or "post"),
        "lang": str(fields.get("lang") or "en"),
        "domain": str(fields.get("domain") or "general"),
        "nature": str(fields.get("nature") or "article"),
        "media_type": str(fields.get("media_type") or "text") or "text",
        "taxonomy_path": str(fields.get("taxonomy_path") or fields.get("domain") or "general"),
        "parent_id": str(fields.get("parent_id") or ""),
        "tags": list(fields.get("tags") or []),
        "summary": str(fields.get("summary") or ""),
        "translation_key": str(fields.get("translation_key") or ""),
        "series": str(fields.get("series") or ""),
        "date": str(data.get("updated_at") or data.get("created_at") or ""),
        "featured": bool(fields.get("featured")),
        "desk_managed": True,
        "preview_ready": bool(preview.get("ready_at") or preview.get("url")),
        "preview_url": str(preview.get("url") or ""),
        "preview_revision": str(preview.get("revision") or ""),
        "workspace_saved_at": str(data.get("workspace_saved_at") or ""),
        "media_count": len(data.get("media") or []),
    }


def list_workspace_entries() -> list[dict]:
    rows = []
    if not SESSION_ROOT.exists():
        return rows
    for d in sorted(SESSION_ROOT.iterdir()):
        if not d.is_dir() or not re.fullmatch(r"[a-f0-9]{32}", d.name):
            continue
        p = d / "session.json"
        if not p.exists():
            continue
        try:
            data = _hydrate_preview_metadata(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
        if _workspace_is_visible(data):
            rows.append(workspace_to_entry(data))
    rows.sort(key=lambda r: str(r.get("date") or ""), reverse=True)
    return rows


def list_entries() -> list[dict]:
    rows = []
    for root, state in ((POSTS_ROOT, "post"), (DRAFTS_ROOT, "draft")):
        for p in sorted(root.glob("*.md")):
            if p.name.startswith("silo-desk-preview-") or p.name == ".gitkeep":
                continue
            try:
                text = p.read_text(encoding="utf-8-sig")
                meta, _, _ = split_frontmatter(text)
            except Exception:
                continue
            rows.append({
                "relpath": safe_rel(p), "state": state, "title": str(meta.get("title") or p.stem),
                "content_id": str(meta.get("content_id") or ""), "kind": str(meta.get("kind") or ""),
                "lang": str(meta.get("lang") or ""), "domain": str(meta.get("domain") or ""),
                "nature": str(meta.get("nature") or ""), "media_type": str(meta.get("media_type") or "text"),
                "taxonomy_path": str(meta.get("taxonomy_path") or ""), "parent_id": str(meta.get("parent_id") or ""),
                "tags": list(meta.get("tags") or []), "summary": str(meta.get("summary") or ""),
                "translation_key": str(meta.get("translation_key") or ""), "series": str(meta.get("series") or ""),
                "date": str(meta.get("date") or (p.name[:10] if state == "post" and re.match(r"^\d{4}-\d{2}-\d{2}", p.name) else "")),
                "featured": bool(meta.get("featured")),
                "desk_managed": bool(meta.get("desk_managed")),
            })
    rows.extend(list_workspace_entries())
    state_order = {"workspace": 0, "draft": 1, "post": 2}
    rows.sort(key=lambda r: (state_order.get(r.get("state"), 9), r.get("domain", ""), r.get("taxonomy_path", ""), r.get("title", "").lower()))
    return rows


def _git_bytes(args, limit=256000):
    """Bound the returned output and the execution time; no external diff tools."""
    with tempfile.TemporaryFile() as output:
        proc = subprocess.run(["git", *args], cwd=REPO, stdout=output,
                              stderr=subprocess.DEVNULL, timeout=15)
        if proc.returncode != 0:
            raise ValueError("Git inspection failed")
        output.seek(0)
        data = output.read(limit + 1)
    return data[:limit], len(data) > limit


def _git_text(args, limit=64000):
    data, truncated = _git_bytes(args, limit)
    return data.decode("utf-8", errors="replace") + ("\n[Output truncated; inspect full Git output locally.]" if truncated else "")


def release_changes(base, tree=None):
    """Compare a working tree or a previously built immutable Git tree to base."""
    args = ["diff", "--no-ext-diff", "--no-renames"]
    refs = [base] + ([tree] if tree else []) + ["--"]
    raw, truncated = _git_bytes(args + ["--name-status", "-z"] + refs)
    parts = raw.split(b"\0")
    if truncated:
        parts = parts[:-1]
    elif parts and not parts[-1]:
        parts.pop()
    rows = [{"status": parts[i].decode("ascii", errors="replace"),
             "path": parts[i+1].decode("utf-8", errors="replace")}
            for i in range(0, len(parts)-1, 2)]
    if tree is None:
        untracked, cut = _git_bytes(["ls-files", "--others", "--exclude-standard", "-z"])
        rows.extend({"status": "A", "path": name.decode("utf-8", errors="replace")}
                    for name in untracked.split(b"\0")[:-1] if name)
        truncated = truncated or cut
    counts = {key: sum(row["status"] == key for row in rows) for key in ("A", "M", "D")}
    return {"files": rows[:500], "counts": counts, "total": len(rows),
            "truncated": truncated or len(rows) > 500,
            "stat": _git_text(args + ["--stat"] + refs, 16000),
            "diff": _git_text(args + ["--no-color", "--no-textconv"] + refs, 64000)}


def git_info() -> dict:
    out = {"available": False, "branch": "", "status": [], "clean": False}
    if not (REPO / ".git").exists():
        return out
    try:
        branch = _git_text(["branch", "--show-current"]).strip()
        status = _git_text(["status", "--short", "--untracked-files=all"])
        try:
            base = _git_text(["rev-parse", "--verify", "origin/main"]).strip()
            source = "origin/main (last fetched)"
        except ValueError:
            base = _git_text(["rev-parse", "--verify", "HEAD"]).strip()
            source = "HEAD (no remote main fetched)"
        out.update(available=True, branch=branch, status=status.splitlines(), clean=not bool(status.strip()), base=base, base_label=source)
        pending = release_changes(base)
        out.update(pending=pending, diff_stat=pending["stat"], diff=pending["diff"])
        out["history"] = []
        raw = _git_text(["log", "-12", "--format=%H%x1f%aI%x1f%s%x00", base], 24000)
        for entry in raw.split("\0"):
            fields = entry.strip("\n").split("\x1f", 2)
            if len(fields) == 3 and re.fullmatch(r"[0-9a-f]{40,64}", fields[0]):
                out["history"].append(dict(zip(("commit", "at", "message"), fields)))
        try:
            out["latest_changes"] = release_changes(base + "^1", base)
        except (ValueError, subprocess.SubprocessError):
            # Initial repository commit has no parent.
            out["latest_changes"] = None
    except Exception as e:
        out["error"] = str(e)
    return out


def validate_review_identity(tree, base):
    """An approval is bound to the exact candidate displayed in the browser."""
    if not all(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40,64}", value) for value in (tree, base)):
        raise ValueError("Build and review a specific release candidate first.")
    return tree, base


def read_release_metadata():
    result = {"preview": "http://127.0.0.1:4001/SILO/", "receipt": None, "publication": None, "candidate": None}
    root = REPO / ".silo" / "desk"
    def read(name):
        path = root / name
        if path.stat().st_size > 32768:
            raise ValueError("Invalid release receipt")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("Invalid release receipt")
        return data
    def sha(value):
        return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{40,64}", value))
    try:
        receipt = read("release-reviewed.json")
        if sha(receipt.get("tree")) and sha(receipt.get("base")) and isinstance(receipt.get("at"), str):
            result["receipt"] = {key: receipt[key] for key in ("tree", "base", "at")}
            result["candidate"] = release_changes(receipt["base"], receipt["tree"])
            # Inspect the saved working tree without touching the actual staging index.
            result["current"] = False
            with tempfile.TemporaryDirectory(prefix="silo-review-") as temp:
                env = {**os.environ, "GIT_INDEX_FILE": str(Path(temp) / "index")}
                def candidate_git(*args):
                    return subprocess.check_output(["git", "-c", "core.filemode=false", *args], cwd=REPO, env=env, stderr=subprocess.DEVNULL, timeout=30).decode().strip()
                candidate_git("read-tree", "HEAD")
                candidate_git("add", "--all")
                result["current"] = candidate_git("write-tree") == receipt["tree"]
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        pass
    try:
        publication = read("release-last-publication.json")
        if sha(publication.get("commit")) and publication.get("state") in ("merged", "verified"):
            result["publication"] = {key: publication.get(key) for key in ("commit", "state", "at", "message", "base", "pr")}
            if sha(publication.get("base")):
                result["publication"]["changes"] = release_changes(publication["base"], publication["commit"])
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        pass
    return result


def agent_info() -> dict:
    # Runtime host-agent state is injected by the Django view from Redis.
    return {"running": False}


def bootstrap() -> dict:
    entries = list_entries()
    def uniq(key):
        return sorted({str(r.get(key) or "") for r in entries if r.get(key)})
    version = {}
    try:
        version = json.loads((REPO / "silo.version.json").read_text(encoding="utf-8-sig"))
    except Exception:
        pass
    return {
        "silo": version,
        "repo": str(REPO),
        "git": git_info(),
        "agent": agent_info(),
        "preview": {"origin": PREVIEW_ORIGIN, "baseurl": BASEURL, "home": f"{PREVIEW_ORIGIN}{BASEURL}/"},
        "entries": entries,
        "suggestions": {"domains": uniq("domain"), "kinds": uniq("kind"), "natures": uniq("nature"), "media_types": uniq("media_type"), "content_ids": uniq("content_id"), "paths": uniq("taxonomy_path")},
        "limits": {"max_upload_mb": round(MAX_UPLOAD_BYTES / 1024 / 1024)},
    }
