from __future__ import annotations

import ipaddress
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import yt_dlp
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Velo Cloud API", version="2.3.2")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

URL_REGEX = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
COMMON_HEIGHTS = [2160, 1440, 1080, 720, 480, 360, 240]
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


class InspectReq(BaseModel):
    url: str


class DownloadReq(BaseModel):
    url: str
    mode: str = "video"
    quality: str = "best"
    audio_format: str = "m4a"
    format_spec: str = ""
    direct_url: str = ""
    title: str = ""
    platform: str = ""
    thumbnail: str | None = None


def _fmt_size(num: int | float | None) -> str | None:
    if not num or num <= 0:
        return None
    size = float(num)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{int(size)} B" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return None


def _label(h: int) -> str:
    return {2160: "4K", 1440: "2K"}.get(h, f"{h}p")


def _platform(url: str, ext: str = "") -> str:
    low = (ext or url).lower()
    for key, name in [
        ("youtube", "YouTube"), ("youtu.be", "YouTube"),
        ("tiktok", "TikTok"), ("instagram", "Instagram"),
        ("facebook", "Facebook"), ("fb.", "Facebook"),
        ("twitter", "X (Twitter)"), ("x.com", "X (Twitter)"),
        ("pinterest", "Pinterest"), ("reddit", "Reddit"),
        ("soundcloud", "SoundCloud"),
    ]:
        if key in low:
            return name
    return ext or "Web"


def _is_safe_public_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        host = parsed.hostname.lower()
        if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            return False
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            pass
        return True
    except Exception:
        return False


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": "Velo",
        "runtime": "vercel",
        "yt_dlp_version": yt_dlp.version.__version__,
        "ffmpeg_available": False,
    }


@app.post("/api/inspect")
def api_inspect(req: InspectReq) -> dict[str, Any]:
    m = URL_REGEX.search(req.url or "")
    url = m.group(0) if m else (req.url or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="الرابط غير صالح")
    if "instagram.com/" in url.lower() and "?" in url:
        url = url.split("?", 1)[0]

    now = time.time()
    cached = _CACHE.get(url)
    if cached and now - cached[0] < 300:
        return cached[1]

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "socket_timeout": 15,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"تعذر قراءة الرابط: {str(exc)[:200]}")

    if not info:
        raise HTTPException(status_code=400, detail="لم يتم العثور على وسائط في هذا الرابط")
    if info.get("_type") == "playlist" and info.get("entries"):
        entries = [e for e in info["entries"] if e]
        if entries:
            info = entries[0]

    formats = info.get("formats") or []
    duration = info.get("duration") or 0
    platform = _platform(url, info.get("extractor_key") or info.get("extractor") or "")

    # Collect muxed (direct video+audio) streams first so downloads work directly without FFmpeg
    height_choice: dict[int, dict[str, Any]] = {}
    best_audio: dict[str, Any] | None = None
    best_audio_score = (-1, -1.0)

    for f in formats:
        f_url = f.get("url") or ""
        if not f_url.startswith("http"):
            continue
        vcodec = f.get("vcodec")
        acodec = f.get("acodec")
        ext = f.get("ext") or ""

        if vcodec == "none" and acodec not in (None, "none"):
            sc = (1 if ext == "m4a" else 0, float(f.get("abr") or f.get("tbr") or 0))
            if sc > best_audio_score:
                best_audio_score = sc
                sz = f.get("filesize") or f.get("filesize_approx") or (
                    int(((f.get("abr") or f.get("tbr") or 128) * 1000 / 8) * duration) if duration else 0
                )
                best_audio = {"url": f_url, "size": sz, "ext": ext}

        if vcodec and vcodec != "none" and acodec not in (None, "none"):
            h = f.get("height") or 0
            w = f.get("width") or 0
            eff_h = min(w, h) if (w and h) else h
            if eff_h <= 0:
                continue
            snapped = next((ch for ch in COMMON_HEIGHTS if abs(eff_h - ch) <= 45), None)
            if not snapped:
                continue
            sz = f.get("filesize") or f.get("filesize_approx") or (
                int(((f.get("tbr") or 1000) * 1000 / 8) * duration) if duration else 0
            )
            sc = (1 if ext == "mp4" else 0, -float(f.get("tbr") or 999999))
            prev = height_choice.get(snapped)
            if not prev or sc > prev["score"]:
                height_choice[snapped] = {"score": sc, "size": sz, "url": f_url, "exact": bool(f.get("filesize"))}

    video_qualities = []
    for h in sorted(height_choice.keys(), reverse=True):
        ch = height_choice[h]
        sz_s = _fmt_size(ch["size"])
        if sz_s and not ch["exact"]:
            sz_s = f"~{sz_s}"
        video_qualities.append({
            "id": str(h),
            "label": _label(h),
            "label_ar": _label(h),
            "height": h,
            "size": sz_s,
            "direct_url": ch["url"],
            "format_spec": "",
        })

    if not video_qualities and info.get("url"):
        video_qualities.append({
            "id": "best",
            "label": "Best Available",
            "label_ar": "أعلى جودة متاحة",
            "height": None,
            "size": _fmt_size(info.get("filesize") or info.get("filesize_approx")),
            "direct_url": info.get("url"),
            "format_spec": "",
        })

    audio_qualities = []
    if best_audio:
        audio_qualities.append({
            "id": "128",
            "label": "128 kbps",
            "label_ar": "128 kbps",
            "size": _fmt_size(best_audio["size"]),
            "direct_url": best_audio["url"],
        })

    thumb = info.get("thumbnail")
    if not thumb and info.get("thumbnails"):
        thumb = info["thumbnails"][-1].get("url")

    result = {
        "url": url,
        "title": info.get("title") or f"{platform} Media",
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration": duration or None,
        "thumbnail": thumb,
        "platform": platform,
        "media_type": "video" if video_qualities else "audio",
        "image_count": 0,
        "image_size": None,
        "video_qualities": video_qualities,
        "audio_qualities": audio_qualities,
        "supports_video": bool(video_qualities),
        "supports_audio": bool(audio_qualities),
        "supports_image": bool(thumb),
        "cloud_direct": True,
    }
    if len(_CACHE) >= 40:
        _CACHE.clear()
    _CACHE[url] = (now, result)
    return result


@app.post("/api/downloads")
def api_download(req: DownloadReq) -> dict[str, Any]:
    target = req.direct_url or req.thumbnail or req.url
    return {
        "direct_download_url": target,
        "job": {
            "id": f"v{int(time.time() * 1000)}",
            "url": req.url,
            "title": req.title or req.url,
            "platform": req.platform or "Web",
            "thumbnail": req.thumbnail,
            "mode": req.mode,
            "quality": req.quality,
            "audio_format": req.audio_format,
            "status": "completed",
            "percent": 100.0,
            "filesize": "",
            "direct_url": target,
        },
    }


@app.get("/api/downloads")
def api_list_downloads() -> dict[str, Any]:
    return {"jobs": []}


@app.get("/api/proxy-image")
async def api_proxy_image(url: str = Query(...)) -> Response:
    if not _is_safe_public_url(url):
        raise HTTPException(status_code=400, detail="Invalid URL")
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code != 200:
                raise HTTPException(status_code=404, detail="Image unavailable")
            ctype = resp.headers.get("content-type", "image/jpeg")
            if not ctype.startswith("image/"):
                raise HTTPException(status_code=400, detail="Not an image")
            if len(resp.content) > 5 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="Image too large")
            return Response(
                content=resp.content,
                media_type=ctype,
                headers={"Cache-Control": "public, max-age=86400"},
            )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail="Failed to fetch image")


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    if (FRONTEND_DIR / "icons").exists():
        app.mount("/icons", StaticFiles(directory=str(FRONTEND_DIR / "icons")), name="icons")


@app.get("/manifest.json")
def manifest() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "manifest.json"), media_type="application/manifest+json")


@app.get("/sw.js")
def sw_js() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "sw.js"), media_type="application/javascript")


@app.get("/styles.css")
def styles_css() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "styles.css"), media_type="text/css")


@app.get("/app.js")
def app_js() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "app.js"), media_type="application/javascript")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))
