from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import subprocess  # nosec B404
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import yt_dlp

logger = logging.getLogger("velo")

BASE_DIR = Path(__file__).resolve().parent.parent
DOWNLOADS_DIR = BASE_DIR / "downloads"
HISTORY_FILE = DOWNLOADS_DIR / "history.json"
SETTINGS_FILE = BASE_DIR / "settings.json"
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)


def _atomic_write_json(path: Path, data: Any) -> None:
    """Write JSON atomically via temp file + replace to avoid corruption."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def load_settings() -> dict[str, Any]:
    defaults = {
        "downloads_dir": str(DOWNLOADS_DIR),
        "auto_cleanup": True,
    }
    if SETTINGS_FILE.exists():
        try:
            saved = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                defaults.update(saved)
        except Exception as exc:
            logger.debug("Failed to load settings: %s", exc)
    Path(defaults["downloads_dir"]).mkdir(parents=True, exist_ok=True)
    return defaults


def save_settings(updates: dict[str, Any]) -> dict[str, Any]:
    current = load_settings()
    if "downloads_dir" in updates and updates["downloads_dir"]:
        target = Path(str(updates["downloads_dir"])).expanduser()
        target.mkdir(parents=True, exist_ok=True)
        current["downloads_dir"] = str(target)
    if "auto_cleanup" in updates:
        current["auto_cleanup"] = bool(updates["auto_cleanup"])
    _atomic_write_json(SETTINGS_FILE, current)
    return current

COMMON_VIDEO_HEIGHTS = [2160, 1440, 1080, 720, 480, 360, 240]
AUDIO_BITRATES = ["320", "128"]

URL_REGEX = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

# Tier-S in-memory TTL cache for inspect_url (5 min, max 50 entries)
_INSPECT_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_INSPECT_CACHE_LOCK = threading.Lock()
_INSPECT_CACHE_TTL = 300.0
_INSPECT_CACHE_MAX = 50


def extract_first_url(raw: str) -> str:
    """Extract the first http(s) URL from shared text (e.g. TikTok/IG share sheet text)."""
    raw = (raw or "").strip()
    match = URL_REGEX.search(raw)
    return match.group(0) if match else raw


def get_ffmpeg_path() -> str:
    """Return path to bundled or system ffmpeg executable."""
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _format_size(num_bytes: int | float | None) -> str | None:
    if not num_bytes or num_bytes <= 0:
        return None
    units = ["B", "KB", "MB", "GB"]
    size = float(num_bytes)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return None


def _label_for_height(height: int) -> str:
    labels = {
        2160: "4K",
        1440: "2K",
        1080: "1080p",
        720: "720p",
        480: "480p",
        360: "360p",
        240: "240p",
    }
    return labels.get(height, f"{height}p")


def _probe_video_dimensions(ffmpeg_path: str, filepath: Path) -> tuple[int, int]:
    """Read actual (width, height) from a downloaded video file via ffmpeg."""
    try:
        proc = subprocess.run(  # nosec B603
            [ffmpeg_path, "-i", str(filepath)],
            capture_output=True,
            text=True,
            timeout=10,
            encoding="utf-8",
            errors="replace",
        )
        # Match e.g. "Video: h264 ..., 1280x720"
        for line in proc.stderr.splitlines():
            if "Video:" in line:
                m = re.search(r",\s*(\d{2,5})x(\d{2,5})(?:[\s,\[]|$)", line)
                if m:
                    return int(m.group(1)), int(m.group(2))
    except Exception as exc:
        logger.debug("Dimension probe failed: %s", exc)
    return 0, 0


def _sanitize_download_filename(name: str) -> str:
    """Remove emojis/symbols that can hang IDM or Windows file dialogs."""
    stem, ext = os.path.splitext(name)
    # Keep Arabic, Latin, digits, spaces, dashes, underscores, parentheses
    clean = re.sub(r"[^\w\s\-\.\(\)\[\]\u0600-\u06FF]", "", stem)
    clean = re.sub(r"\s+", " ", clean).strip(" ._")
    if not clean:
        clean = "velo_media"
    return f"{clean[:80]}{ext}"
def _estimate_url_size(url: str) -> int:
    """Quick HEAD request to get Content-Length for an image URL."""
    try:
        import httpx
        with httpx.Client(follow_redirects=True, timeout=3.0) as client:
            resp = client.head(url, headers={"User-Agent": "Mozilla/5.0"})
            cl = resp.headers.get("content-length")
            if cl and cl.isdigit():
                return int(cl)
    except Exception as exc:
        logger.debug("HEAD size estimate failed: %s", exc)
    return 0


def _detect_platform(url: str, extractor_key: str = "") -> str:
    low = (extractor_key or url).lower()
    if "youtube" in low or "youtu.be" in low:
        return "YouTube"
    if "tiktok" in low:
        return "TikTok"
    if "instagram" in low:
        return "Instagram"
    if "facebook" in low or "fb." in low:
        return "Facebook"
    if "twitter" in low or "x.com" in low:
        return "X (Twitter)"
    if "pinterest" in low or "pin.it" in low:
        return "Pinterest"
    if "reddit" in low:
        return "Reddit"
    if "snapchat" in low:
        return "Snapchat"
    if "vimeo" in low:
        return "Vimeo"
    if "soundcloud" in low:
        return "SoundCloud"
    return extractor_key or "Web"


def _inspect_with_gallery_dl(url: str) -> dict[str, Any] | None:
    """Fallback inspector for image posts / carousels via gallery-dl."""
    gallery_dl_bin = shutil.which("gallery-dl")
    if not gallery_dl_bin:
        venv_bin = Path(sys.executable).parent / ("gallery-dl.exe" if os.name == "nt" else "gallery-dl")
        if venv_bin.exists():
            gallery_dl_bin = str(venv_bin)
    if not gallery_dl_bin:
        return None

    try:
        proc = subprocess.run(
            [gallery_dl_bin, "--dump-json", "--range", "1-10", url],
            capture_output=True,
            text=True,
            timeout=25,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None

        data = json.loads(proc.stdout)
        images: list[dict[str, Any]] = []
        title = ""
        uploader = ""
        platform = _detect_platform(url)

        for entry in data:
            if not isinstance(entry, list) or len(entry) < 2:
                continue
            code = entry[0]
            if code == 2 and isinstance(entry[1], dict):
                meta = entry[1]
                title = title or meta.get("description") or meta.get("title") or meta.get("post_id") or ""
                uploader = uploader or meta.get("username") or meta.get("author", {}).get("name", "") if isinstance(meta.get("author"), dict) else (meta.get("username") or "")
                platform = _detect_platform(url, str(meta.get("category", "")))
            elif code == 3 and len(entry) >= 3:
                img_url = entry[1]
                meta = entry[2] if isinstance(entry[2], dict) else {}
                if isinstance(img_url, str) and img_url.startswith("http"):
                    images.append({
                        "url": img_url,
                        "width": meta.get("width"),
                        "height": meta.get("height"),
                        "ext": meta.get("extension", "jpg"),
                    })
                    if not title:
                        title = meta.get("description") or meta.get("filename") or ""
                    if not uploader:
                        uploader = meta.get("username") or ""

        if not images:
            return None

        clean_title = (str(title).strip().splitlines()[0][:100]) if title else f"{platform} Image"
        total_img_bytes = sum(_estimate_url_size(img["url"]) for img in images[:5])
        if len(images) > 5 and total_img_bytes > 0:
            total_img_bytes = int(total_img_bytes * (len(images) / 5))
        return {
            "url": url,
            "title": clean_title,
            "uploader": str(uploader or ""),
            "duration": None,
            "thumbnail": images[0]["url"],
            "platform": platform,
            "media_type": "image",
            "image_count": len(images),
            "image_size": _format_size(total_img_bytes),
            "video_qualities": [],
            "audio_qualities": [],
            "supports_video": False,
            "supports_audio": False,
            "supports_image": True,
        }
    except Exception:
        return None


def inspect_url(raw_url: str) -> dict[str, Any]:
    """Inspect a media URL (single item or playlist) with a 5-min TTL cache."""
    url = extract_first_url(raw_url)
    if not url or not url.lower().startswith(("http://", "https://")):
        raise ValueError("الرابط غير صالح. تأكد من لصق رابط يبدأ بـ http:// أو https://")

    now = time.time()
    with _INSPECT_CACHE_LOCK:
        cached = _INSPECT_CACHE.get(url)
        if cached and (now - cached[0]) < _INSPECT_CACHE_TTL:
            return cached[1]

    result = _inspect_url_uncached(url)
    with _INSPECT_CACHE_LOCK:
        if len(_INSPECT_CACHE) >= _INSPECT_CACHE_MAX:
            oldest_key = min(_INSPECT_CACHE, key=lambda k: _INSPECT_CACHE[k][0])
            _INSPECT_CACHE.pop(oldest_key, None)
        _INSPECT_CACHE[url] = (time.time(), result)
    return result


def _inspect_url_uncached(url: str) -> dict[str, Any]:

    # Quick playlist detection (e.g. YouTube playlist?list=... or SoundCloud set)
    is_explicit_playlist = ("list=" in url and ("/playlist" in url or "watch?v=" not in url)) or "/sets/" in url
    if is_explicit_playlist:
        pl_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "extract_flat": "in_playlist",
            "socket_timeout": 20,
        }
        try:
            with yt_dlp.YoutubeDL(pl_opts) as ydl:
                pl_info = ydl.extract_info(url, download=False)
            if pl_info and pl_info.get("_type") == "playlist" and pl_info.get("entries"):
                entries = [e for e in pl_info["entries"] if e]
                if len(entries) > 1:
                    platform = _detect_platform(url, pl_info.get("extractor_key") or "")
                    items = []
                    for idx, e in enumerate(entries[:100], start=1):
                        item_url = e.get("url") or e.get("webpage_url") or ""
                        if item_url and not item_url.startswith("http") and "youtube" in platform.lower():
                            item_url = f"https://www.youtube.com/watch?v={item_url}"
                        thumb = e.get("thumbnail")
                        if not thumb and e.get("thumbnails"):
                            thumb = e["thumbnails"][-1].get("url")
                        items.append({
                            "index": idx,
                            "url": item_url,
                            "title": e.get("title") or f"Item {idx}",
                            "duration": e.get("duration"),
                            "thumbnail": thumb,
                        })
                    first_thumb = items[0]["thumbnail"] if items else None
                    return {
                        "url": url,
                        "title": pl_info.get("title") or f"{platform} Playlist",
                        "uploader": pl_info.get("uploader") or pl_info.get("channel") or "",
                        "duration": None,
                        "thumbnail": first_thumb,
                        "platform": platform,
                        "media_type": "playlist",
                        "is_playlist": True,
                        "playlist_count": len(items),
                        "playlist_items": items,
                        "video_qualities": [
                            {"id": str(h), "label": _label_for_height(h), "label_ar": _label_for_height(h), "height": h, "size": None, "format_spec": ""}
                            for h in [1080, 720, 480, 360]
                        ],
                        "audio_qualities": [
                            {"id": br, "label": f"{br} kbps", "label_ar": f"{br} kbps", "size": None}
                            for br in AUDIO_BITRATES
                        ],
                        "supports_video": True,
                        "supports_audio": True,
                        "supports_image": False,
                    }
        except Exception as exc:
            logger.debug("Playlist probe fell back to single item: %s", exc)

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "extract_flat": False,
        "socket_timeout": 20,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as ydl_err:
        # Fallback to gallery-dl for images / galleries
        gallery_info = _inspect_with_gallery_dl(url)
        if gallery_info:
            return gallery_info
        raise ValueError(f"تعذر قراءة الرابط: {str(ydl_err)[:220]}")

    if not info:
        gallery_info = _inspect_with_gallery_dl(url)
        if gallery_info:
            return gallery_info
        raise ValueError("لم يتم العثور على وسائط في هذا الرابط.")

    # If playlist/carousel returned entries, inspect first entry for preview
    if info.get("_type") == "playlist" and info.get("entries"):
        entries = [e for e in info["entries"] if e]
        if entries:
            info = entries[0]

    formats = info.get("formats") or []
    platform = _detect_platform(url, info.get("extractor_key") or info.get("extractor") or "")
    duration = info.get("duration") or 0

    # Pick the exact best audio format (prefer standard non-drc m4a for mp4 muxing)
    best_audio_fmt: dict[str, Any] | None = None
    best_audio_size = 0
    best_audio_score = (-1, -1, -1.0)
    for f in formats:
        if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none"):
            is_m4a = 1 if f.get("ext") == "m4a" else 0
            is_not_drc = 0 if "-drc" in str(f.get("format_id", "")) else 1
            abr = float(f.get("abr") or f.get("tbr") or 0)
            sc = (is_m4a, is_not_drc, abr)
            if sc > best_audio_score:
                best_audio_score = sc
                best_audio_fmt = f

    if best_audio_fmt:
        best_audio_size = best_audio_fmt.get("filesize") or best_audio_fmt.get("filesize_approx") or 0
        if not best_audio_size and duration and (best_audio_fmt.get("abr") or best_audio_fmt.get("tbr")):
            best_audio_size = int(((best_audio_fmt.get("abr") or best_audio_fmt.get("tbr")) * 1000 / 8) * duration)
    elif duration:
        best_audio_size = int((128 * 1000 / 8) * duration)

    best_audio_id = best_audio_fmt.get("format_id") if best_audio_fmt else None

    # Collect exact best stream per standard height (prefer mp4 to match actual download)
    height_choice: dict[int, dict[str, Any]] = {}
    has_video = False
    for f in formats:
        vcodec = f.get("vcodec")
        height = f.get("height")
        width = f.get("width")
        if vcodec and vcodec != "none" and height:
            has_video = True
            effective_h = min(width, height) if (width and height) else height
            snapped = None
            for ch in COMMON_VIDEO_HEIGHTS:
                if abs(effective_h - ch) <= 45:
                    snapped = ch
                    break
            if snapped is None:
                continue

            is_mp4 = f.get("ext") == "mp4"
            has_audio_in_stream = f.get("acodec") not in (None, "none")
            tbr = f.get("vbr") or f.get("tbr") or 0

            sz = f.get("filesize") or f.get("filesize_approx") or 0
            exact_sz = bool(f.get("filesize"))
            if not sz and duration and tbr:
                sz = int((tbr * 1000 / 8) * duration)
            if not has_audio_in_stream and sz and best_audio_size:
                sz += best_audio_size

            # Prefer mp4 + smallest efficient bitrate (AV1/H.264) for smaller size at same quality
            score = (
                2 if is_mp4 else 1,
                1 if (has_audio_in_stream or best_audio_id) else 0,
                1 if exact_sz else 0,
                -(tbr if tbr > 0 else 999999),
            )
            prev = height_choice.get(snapped)
            if not prev or score > prev["score"]:
                fmt_id = f.get("format_id")
                if fmt_id and not has_audio_in_stream and best_audio_id:
                    fmt_spec = f"{fmt_id}+{best_audio_id}"
                else:
                    fmt_spec = fmt_id or ""
                height_choice[snapped] = {
                    "score": score,
                    "size": sz,
                    "exact": exact_sz and (has_audio_in_stream or bool(best_audio_fmt and best_audio_fmt.get("filesize"))),
                    "format_spec": fmt_spec,
                }

    # Fallback if format list lacks height info (e.g. direct video URL)
    if not has_video and (info.get("ext") in {"mp4", "webm", "mkv", "mov"} or info.get("url")):
        has_video = True

    video_qualities: list[dict[str, Any]] = []
    if has_video:
        if height_choice:
            max_h = max(height_choice.keys())
            fallback_bitrates = {480: 900, 360: 550}
            for extra_h in (480, 360):
                if extra_h < max_h and extra_h not in height_choice:
                    if duration:
                        est_sz = int((fallback_bitrates[extra_h] * 1000 / 8) * duration)
                    elif height_choice[max_h]["size"]:
                        est_sz = int(height_choice[max_h]["size"] * (extra_h / max_h) ** 1.6)
                    else:
                        est_sz = 0
                    height_choice[extra_h] = {
                        "score": (0, 0, 0, 0),
                        "size": est_sz,
                        "exact": False,
                        "format_spec": "",
                    }

            for h in sorted(height_choice.keys(), reverse=True):
                item = height_choice[h]
                sz_str = _format_size(item["size"])
                if sz_str and not item["exact"]:
                    sz_str = f"~{sz_str}"
                video_qualities.append({
                    "id": str(h),
                    "label": _label_for_height(h),
                    "label_ar": _label_for_height(h),
                    "height": h,
                    "size": sz_str,
                    "format_spec": item["format_spec"],
                })
        else:
            fallback_sz = info.get("filesize") or info.get("filesize_approx") or 0
            video_qualities.append({
                "id": "best",
                "label": "Best Available",
                "label_ar": "أعلى جودة متاحة",
                "height": None,
                "size": _format_size(fallback_sz),
                "format_spec": "",
            })

    audio_qualities = []
    for br in AUDIO_BITRATES:
        est_bytes = int((int(br) * 1000 / 8) * duration) if duration else best_audio_size
        audio_qualities.append({
            "id": br,
            "label": f"{br} kbps",
            "label_ar": f"{br} kbps",
            "size": _format_size(est_bytes),
        })

    thumbnail = info.get("thumbnail")
    if not thumbnail and info.get("thumbnails"):
        thumbnail = info["thumbnails"][-1].get("url")

    image_size = _format_size(_estimate_url_size(thumbnail)) if thumbnail else None
    media_type = "video" if has_video else "audio"

    return {
        "url": url,
        "title": info.get("title") or f"{platform} Media",
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration": info.get("duration"),
        "thumbnail": thumbnail,
        "platform": platform,
        "media_type": media_type,
        "image_count": 0,
        "image_size": image_size,
        "video_qualities": video_qualities,
        "audio_qualities": audio_qualities,
        "supports_video": has_video,
        "supports_audio": True,
        "supports_image": bool(thumbnail),
    }


@dataclass
class DownloadJob:
    id: str
    url: str
    title: str
    platform: str
    thumbnail: str | None
    mode: str  # "video" | "audio" | "image"
    quality: str  # "best" | "1080" | "320" ...
    audio_format: str = "mp3"  # "mp3" | "m4a"
    format_spec: str = ""  # exact yt-dlp format_id spec matched during inspect
    client_id: str = "default"  # isolates history per visitor/device
    status: str = "queued"  # queued | downloading | processing | completed | failed | cancelled
    percent: float = 0.0
    speed: str = ""
    eta: str = ""
    filename: str = ""
    filepath: str = ""
    filesize: str = ""
    error: str = ""
    file_cleaned: bool = False
    created_at: float = field(default_factory=time.time)
    completed_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CancelledError(Exception):
    pass


class DownloadManager:
    def __init__(self, max_workers: int = 3):
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._jobs: dict[str, DownloadJob] = {}
        self._cancel_flags: dict[str, threading.Event] = {}
        self._listeners: list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[str], str]] = []
        self._ffmpeg_path = get_ffmpeg_path()
        self._cleanup_timers: dict[str, threading.Timer] = {}
        self._load_history()

    def get_downloads_dir(self) -> Path:
        p = Path(load_settings()["downloads_dir"])
        p.mkdir(parents=True, exist_ok=True)
        return p

    def schedule_cleanup(self, job_id: str, delay_seconds: int = 180) -> None:
        """Delete temporary file after browser/IDM finishes pulling it, if auto_cleanup is enabled."""
        if not load_settings().get("auto_cleanup", True):
            return
        with self._lock:
            existing = self._cleanup_timers.pop(job_id, None)
            if existing:
                existing.cancel()
            timer = threading.Timer(delay_seconds, self._cleanup_job_file, args=(job_id,))
            timer.daemon = True
            self._cleanup_timers[job_id] = timer
            timer.start()

    def _cleanup_job_file(self, job_id: str) -> None:
        if not load_settings().get("auto_cleanup", True):
            return
        with self._lock:
            self._cleanup_timers.pop(job_id, None)
            job = self._jobs.get(job_id)
            if not job or not job.filepath:
                return
            fp = Path(job.filepath)
        try:
            if fp.exists():
                fp.unlink()
        except OSError:
            return
        self._update_job(job_id, file_cleaned=True)
        self._save_history()

    def _load_history(self) -> None:
        if not HISTORY_FILE.exists():
            return
        try:
            raw = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            for item in raw:
                job = DownloadJob(**item)
                # Mark any previously in-progress jobs as failed on restart
                if job.status in ("queued", "downloading", "processing"):
                    job.status = "failed"
                    job.error = "Interrupted by restart"
                self._jobs[job.id] = job
        except Exception as exc:
            logger.debug("Failed to load history: %s", exc)

    def _save_history(self) -> None:
        try:
            items = [
                j.to_dict()
                for j in sorted(self._jobs.values(), key=lambda x: x.created_at, reverse=True)[:100]
            ]
            _atomic_write_json(HISTORY_FILE, items)
        except Exception as exc:
            logger.debug("Failed to save history: %s", exc)

    def subscribe(self, loop: asyncio.AbstractEventLoop, client_id: str = "default") -> asyncio.Queue[str]:
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=50)
        with self._lock:
            self._listeners.append((loop, q, client_id))
        return q

    def unsubscribe(self, q: asyncio.Queue[str]) -> None:
        with self._lock:
            self._listeners = [(lp, lq, cid) for lp, lq, cid in self._listeners if lq is not q]

    def _broadcast(self, only_client_id: str | None = None) -> None:
        with self._lock:
            listeners = list(self._listeners)
        cache: dict[str, str] = {}
        for loop, q, cid in listeners:
            if only_client_id and cid != only_client_id:
                continue
            if cid not in cache:
                cache[cid] = json.dumps({"jobs": self.list_jobs(cid)}, ensure_ascii=False)
            try:
                loop.call_soon_threadsafe(self._enqueue_drop_old, q, cache[cid])
            except Exception as exc:
                logger.debug("SSE broadcast skipped for closed loop: %s", exc)

    @staticmethod
    def _enqueue_drop_old(q: asyncio.Queue[str], item: str) -> None:
        if q.full():
            try:
                q.get_nowait()
            except asyncio.QueueEmpty:
                logger.debug("SSE queue already empty")
        try:
            q.put_nowait(item)
        except asyncio.QueueFull:
            logger.debug("SSE queue full, dropping frame")

    def list_jobs(self, client_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            jobs = [
                j for j in self._jobs.values()
                if (client_id is None or j.client_id == client_id)
            ]
            jobs.sort(key=lambda x: x.created_at, reverse=True)
            return [j.to_dict() for j in jobs]

    def get_job(self, job_id: str) -> DownloadJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def enqueue(
        self,
        url: str,
        mode: str = "video",
        quality: str = "best",
        audio_format: str = "mp3",
        format_spec: str = "",
        title: str = "",
        platform: str = "",
        thumbnail: str | None = None,
        client_id: str = "default",
    ) -> dict[str, Any]:
        clean_url = extract_first_url(url)
        job_id = uuid.uuid4().hex[:10]
        job = DownloadJob(
            id=job_id,
            url=clean_url,
            title=title or clean_url,
            platform=platform or _detect_platform(clean_url),
            thumbnail=thumbnail,
            mode=mode,
            quality=quality,
            audio_format=audio_format if audio_format in ("mp3", "m4a") else "mp3",
            format_spec=format_spec or "",
            client_id=client_id or "default",
        )
        cancel_event = threading.Event()
        with self._lock:
            self._jobs[job_id] = job
            self._cancel_flags[job_id] = cancel_event
        self._save_history()
        self._broadcast(only_client_id=job.client_id)
        self._executor.submit(self._run_job, job_id)
        return job.to_dict()

    def delete_or_cancel(
        self, job_id: str, client_id: str | None = None, delete_file: bool = False
    ) -> bool:
        file_to_delete: Path | None = None
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return False
            if client_id and job.client_id != client_id:
                return False
            owner_id = job.client_id
            if job.status in ("queued", "downloading", "processing"):
                flag = self._cancel_flags.get(job_id)
                if flag:
                    flag.set()
                job.status = "cancelled"
                job.speed = ""
                job.eta = ""
            else:
                if delete_file and job.filepath:
                    file_to_delete = Path(job.filepath)
                self._jobs.pop(job_id, None)
                self._cancel_flags.pop(job_id, None)
        if file_to_delete and file_to_delete.exists():
            try:
                file_to_delete.unlink()
            except OSError as exc:
                logger.debug("Could not delete file on user request: %s", exc)
        self._save_history()
        self._broadcast(only_client_id=owner_id)
        return True

    def _update_job(self, job_id: str, **kwargs: Any) -> None:
        owner_id = None
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            owner_id = job.client_id
            for k, v in kwargs.items():
                setattr(job, k, v)
        self._broadcast(only_client_id=owner_id)

    def _run_job(self, job_id: str) -> None:
        job = self.get_job(job_id)
        if not job:
            return
        cancel_event = self._cancel_flags.get(job_id)
        if cancel_event and cancel_event.is_set():
            return

        self._update_job(job_id, status="downloading", percent=0.0)

        try:
            if job.mode == "image":
                self._download_images(job_id, job, cancel_event)
            else:
                self._download_with_ytdlp(job_id, job, cancel_event)
        except CancelledError:
            self._update_job(job_id, status="cancelled", speed="", eta="")
        except Exception as exc:
            self._update_job(
                job_id,
                status="failed",
                speed="",
                eta="",
                error=str(exc)[:260],
            )
        finally:
            self._save_history()
            self._broadcast()

    def _download_images(
        self, job_id: str, job: DownloadJob, cancel_event: threading.Event | None
    ) -> None:
        gallery_dl_bin = shutil.which("gallery-dl")
        if not gallery_dl_bin:
            venv_bin = Path(sys.executable).parent / ("gallery-dl.exe" if os.name == "nt" else "gallery-dl")
            if venv_bin.exists():
                gallery_dl_bin = str(venv_bin)

        target_dir = self.get_downloads_dir() / f"images_{job.id}"
        target_dir.mkdir(parents=True, exist_ok=True)

        downloaded_files: list[Path] = []
        if gallery_dl_bin:
            proc = subprocess.run(
                [gallery_dl_bin, "-D", str(target_dir), job.url],
                capture_output=True,
                text=True,
                timeout=90,
                encoding="utf-8",
                errors="replace",
            )
            if cancel_event and cancel_event.is_set():
                raise CancelledError()
            downloaded_files = [p for p in target_dir.rglob("*") if p.is_file()]

        # Fallback: download thumbnail directly if gallery-dl couldn't grab the image
        if not downloaded_files and job.thumbnail:
            import httpx
            resp = httpx.get(job.thumbnail, follow_redirects=True, timeout=30)
            resp.raise_for_status()
            ctype = resp.headers.get("content-type", "")
            ext = "png" if "png" in ctype else ("webp" if "webp" in ctype else "jpg")
            safe_name = re.sub(r'[\\/*?:"<>|]', "_", job.title)[:80].strip() or f"image_{job.id}"
            out_file = self.get_downloads_dir() / f"{safe_name}.{ext}"
            out_file.write_bytes(resp.content)
            downloaded_files = [out_file]
            shutil.rmtree(target_dir, ignore_errors=True)

        if not downloaded_files:
            raise RuntimeError("تعذر تحميل الصور من هذا الرابط.")

        dl_dir = self.get_downloads_dir()
        if len(downloaded_files) == 1:
            final_file = downloaded_files[0]
            if final_file.parent == target_dir:
                dest = dl_dir / final_file.name
                if dest.exists():
                    dest = dl_dir / f"{final_file.stem}_{job.id}{final_file.suffix}"
                shutil.move(str(final_file), str(dest))
                shutil.rmtree(target_dir, ignore_errors=True)
                final_file = dest
        else:
            # Zip multiple images cleanly so mobile/web users can download all at once
            zip_base = dl_dir / f"velo_images_{job.id}"
            archive_path = shutil.make_archive(str(zip_base), "zip", str(target_dir))
            final_file = Path(archive_path)

        self._update_job(
            job_id,
            status="completed",
            percent=100.0,
            speed="",
            eta="",
            filename=final_file.name,
            filepath=str(final_file),
            filesize=_format_size(final_file.stat().st_size) or "",
            completed_at=time.time(),
        )

    def _download_with_ytdlp(
        self, job_id: str, job: DownloadJob, cancel_event: threading.Event | None
    ) -> None:
        last_emit = 0.0
        final_filepath = ""

        def progress_hook(d: dict[str, Any]) -> None:
            nonlocal last_emit, final_filepath
            if cancel_event and cancel_event.is_set():
                raise CancelledError()
            status = d.get("status")
            if status == "downloading":
                now = time.time()
                if now - last_emit < 0.25:
                    return
                last_emit = now
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes") or 0
                pct = (downloaded / total * 100.0) if total > 0 else 0.0
                spd = d.get("speed")
                speed_str = f"{_format_size(spd)}/s" if spd else ""
                eta = d.get("eta")
                eta_str = f"{int(eta)}s" if isinstance(eta, (int, float)) else ""
                self._update_job(
                    job_id,
                    status="downloading",
                    percent=round(min(pct, 99.5), 1),
                    speed=speed_str,
                    eta=eta_str,
                )
            elif status == "finished":
                final_filepath = d.get("filename") or ""
                self._update_job(job_id, status="processing", percent=99.5, speed="", eta="")

        def postprocessor_hook(d: dict[str, Any]) -> None:
            nonlocal final_filepath
            if d.get("status") == "finished":
                fp = d.get("info_dict", {}).get("filepath")
                if fp:
                    final_filepath = fp

        dl_dir = self.get_downloads_dir()
        outtmpl = str(dl_dir / "%(title).90B [%(id)s].%(ext)s")
        ydl_opts: dict[str, Any] = {
            "outtmpl": outtmpl,
            "ffmpeg_location": self._ffmpeg_path,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "restrictfilenames": False,
            "windowsfilenames": True,
            "progress_hooks": [progress_hook],
            "postprocessor_hooks": [postprocessor_hook],
        }

        if job.mode == "audio":
            ydl_opts["format"] = "bestaudio[ext=m4a]/bestaudio/best" if job.audio_format == "m4a" else "bestaudio/best"
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": job.audio_format,
                    "preferredquality": "2" if job.quality == "320" else "6",
                }
            ]
        else:
            if job.quality.isdigit():
                h = int(job.quality)
                height_fallback = (
                    f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/"
                    f"bestvideo[height<={h}]+bestaudio/"
                    f"best[height<={h}]/best"
                )
                ydl_opts["format"] = (
                    f"{job.format_spec}/{height_fallback}" if job.format_spec else height_fallback
                )
            elif job.format_spec:
                ydl_opts["format"] = f"{job.format_spec}/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best"
            else:
                ydl_opts["format"] = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"
            ydl_opts["merge_output_format"] = "mp4"

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(job.url, download=True)
            if not final_filepath and info:
                prepared = ydl.prepare_filename(info)
                if job.mode == "audio":
                    prepared = str(Path(prepared).with_suffix(f".{job.audio_format}"))
                elif Path(prepared).with_suffix(".mp4").exists():
                    prepared = str(Path(prepared).with_suffix(".mp4"))
                final_filepath = prepared

        fp = Path(final_filepath) if final_filepath else None
        if not fp or not fp.exists():
            # Locate newest matching file in downloads dir as safety net
            candidates = sorted(
                [p for p in dl_dir.iterdir() if p.is_file() and p.name != "history.json"],
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            fp = candidates[0] if candidates else None

        if not fp or not fp.exists():
            raise RuntimeError("اكتمل التحميل لكن تعذر العثور على الملف النهائي.")

        # If user requested a lower video height (e.g. 480p / 360p) and the platform
        # only provided a higher stream, probe actual file dimensions and downscale with FFmpeg
        if job.mode == "video" and job.quality.isdigit():
            target_h = int(job.quality)
            actual_w, actual_h = _probe_video_dimensions(self._ffmpeg_path, fp)
            effective_actual = min(actual_w, actual_h) if (actual_w and actual_h) else actual_h
            if effective_actual > target_h + 45:
                self._update_job(job_id, status="processing", percent=99.5, speed="", eta="")
                scaled_fp = fp.with_name(f"{fp.stem}_{target_h}p.mp4")
                scale_expr = f"scale='if(gt(iw,ih),-2,{target_h})':'if(gt(iw,ih),{target_h},-2)'"
                # Target video bitrate matching our inspect_url estimate (total: 900k for 480p, 550k for 360p)
                v_bitrate = "770k" if target_h >= 480 else "420k"
                v_maxrate = "850k" if target_h >= 480 else "480k"
                proc = subprocess.run(  # nosec B603
                    [
                        self._ffmpeg_path,
                        "-y",
                        "-i",
                        str(fp),
                        "-vf",
                        scale_expr,
                        "-c:v",
                        "libx264",
                        "-preset",
                        "fast",
                        "-b:v",
                        v_bitrate,
                        "-maxrate",
                        v_maxrate,
                        "-bufsize",
                        "1200k",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "128k",
                        "-movflags",
                        "+faststart",
                        str(scaled_fp),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=600,
                )
                if proc.returncode == 0 and scaled_fp.exists():
                    try:
                        fp.unlink()
                    except OSError as exc:
                        logger.debug("Could not remove original before scaled file: %s", exc)
                    fp = scaled_fp

        self._update_job(
            job_id,
            status="completed",
            percent=100.0,
            speed="",
            eta="",
            filename=fp.name,
            filepath=str(fp),
            filesize=_format_size(fp.stat().st_size) or "",
            completed_at=time.time(),
        )
