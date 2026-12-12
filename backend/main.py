from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import socket
import subprocess  # nosec B404
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import yt_dlp
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from engine import (
    BASE_DIR,
    DOWNLOADS_DIR,
    DownloadManager,
    _sanitize_download_filename,
    get_ffmpeg_path,
    inspect_url,
    load_settings,
    save_settings,
)

FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Velo Media Downloader", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

manager = DownloadManager(max_workers=3)


class InspectRequest(BaseModel):
    url: str


class EnqueueRequest(BaseModel):
    url: str
    mode: str = "video"
    quality: str = "best"
    audio_format: str = "mp3"
    format_spec: str = ""
    title: str = ""
    platform: str = ""
    thumbnail: str | None = None


class SettingsRequest(BaseModel):
    downloads_dir: str | None = None
    auto_cleanup: bool | None = None


class BatchEnqueueRequest(BaseModel):
    items: list[EnqueueRequest]
def _get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def _is_local_request(request: Request) -> bool:
    host = request.client.host if request.client else ""
    fwd = request.headers.get("x-forwarded-for") or request.headers.get("cf-connecting-ip")
    return (not fwd) and host in ("127.0.0.1", "::1", "localhost")


@app.get("/api/settings")
async def api_get_settings() -> dict[str, Any]:
    return load_settings()


@app.post("/api/settings")
async def api_save_settings(req: SettingsRequest, request: Request) -> dict[str, Any]:
    if not _is_local_request(request):
        raise HTTPException(status_code=403, detail="الإعدادات متاحة محليًا فقط")
    updates: dict[str, Any] = {}
    if req.downloads_dir is not None:
        updates["downloads_dir"] = req.downloads_dir
    if req.auto_cleanup is not None:
        updates["auto_cleanup"] = req.auto_cleanup
    try:
        return save_settings(updates)
    except Exception as err:
        raise HTTPException(status_code=400, detail=f"مسار غير صالح: {str(err)[:160]}")


@app.post("/api/settings/browse-folder")
async def api_browse_folder(request: Request) -> dict[str, Any]:
    """Open native Windows folder picker dialog when running locally."""
    if os.name != "nt" or not _is_local_request(request):
        return {"path": ""}

    def _pick() -> str:
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
            "$f.Description = 'Select Velo Downloads Folder'; "
            "if ($f.ShowDialog() -eq 'OK') { Write-Output $f.SelectedPath }"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-STA", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=120,
        )
        return proc.stdout.strip()

    chosen = await asyncio.to_thread(_pick)
    if chosen:
        save_settings({"downloads_dir": chosen})
    return {"path": chosen}


@app.get("/api/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": "Velo",
        "yt_dlp_version": yt_dlp.version.__version__,
        "ffmpeg_available": bool(get_ffmpeg_path()),
        "downloads_dir": str(DOWNLOADS_DIR),
        "local_ip": _get_local_ip(),
    }


@app.post("/api/inspect")
async def api_inspect(req: InspectRequest) -> dict[str, Any]:
    try:
        return await asyncio.to_thread(inspect_url, req.url)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=500, detail=f"خطأ غير متوقع: {str(err)[:200]}")


def _get_client_id(request: Request, client_id: str | None = None) -> str:
    cid = client_id or request.headers.get("x-velo-client") or "default"
    return cid[:64]


@app.get("/api/downloads")
async def api_list_downloads(request: Request, client_id: str | None = Query(default=None)) -> dict[str, Any]:
    cid = _get_client_id(request, client_id)
    return {"jobs": manager.list_jobs(cid)}


@app.post("/api/downloads")
async def api_enqueue_download(req: EnqueueRequest, request: Request) -> dict[str, Any]:
    if not req.url or not req.url.strip():
        raise HTTPException(status_code=400, detail="الرابط مطلوب")
    cid = _get_client_id(request)
    job = manager.enqueue(
        url=req.url,
        mode=req.mode,
        quality=req.quality,
        audio_format=req.audio_format,
        format_spec=req.format_spec,
        title=req.title,
        platform=req.platform,
        thumbnail=req.thumbnail,
        client_id=cid,
    )
    return {"job": job}


@app.post("/api/downloads/batch")
async def api_enqueue_batch(req: BatchEnqueueRequest, request: Request) -> dict[str, Any]:
    cid = _get_client_id(request)
    jobs = []
    for item in req.items[:100]:
        if item.url and item.url.strip():
            jobs.append(
                manager.enqueue(
                    url=item.url,
                    mode=item.mode,
                    quality=item.quality,
                    audio_format=item.audio_format,
                    format_spec=item.format_spec,
                    title=item.title,
                    platform=item.platform,
                    thumbnail=item.thumbnail,
                    client_id=cid,
                )
            )
    return {"jobs": jobs}


@app.delete("/api/downloads/{job_id}")
async def api_delete_download(
    job_id: str,
    request: Request,
    delete_file: bool = Query(default=False),
) -> dict[str, Any]:
    cid = _get_client_id(request)
    ok = manager.delete_or_cancel(job_id, client_id=cid, delete_file=delete_file)
    if not ok:
        raise HTTPException(status_code=404, detail="التحميل غير موجود")
    return {"ok": True}


@app.get("/api/downloads/stream")
async def api_stream_downloads(request: Request, client_id: str | None = Query(default=None)) -> StreamingResponse:
    cid = _get_client_id(request, client_id)
    loop = asyncio.get_running_loop()
    queue = manager.subscribe(loop, client_id=cid)

    async def event_generator():
        try:
            initial = json.dumps({"jobs": manager.list_jobs(cid)}, ensure_ascii=False)
            yield f"data: {initial}\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            manager.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/downloads/{job_id}/file")
async def api_download_file(job_id: str) -> FileResponse:
    job = manager.get_job(job_id)
    if not job or not job.filepath:
        raise HTTPException(status_code=404, detail="الملف غير موجود")
    fp = Path(job.filepath)
    if not fp.exists():
        raise HTTPException(status_code=404, detail="تم حذف الملف من الجهاز")
    # Schedule auto-cleanup after a safe grace period (supports IDM multi-part downloads)
    manager.schedule_cleanup(job_id, delay_seconds=180)
    safe_filename = _sanitize_download_filename(fp.name)
    return FileResponse(
        path=str(fp),
        filename=safe_filename,
        media_type="application/octet-stream",
        content_disposition_type="attachment",
    )


@app.post("/api/downloads/{job_id}/open-folder")
async def api_open_folder(job_id: str, request: Request) -> dict[str, Any]:
    if not _is_local_request(request):
        raise HTTPException(status_code=403, detail="متاح محليًا فقط")
    job = manager.get_job(job_id)
    if not job or not job.filepath:
        raise HTTPException(status_code=404, detail="الملف غير موجود")
    fp = Path(job.filepath)
    if not fp.exists():
        raise HTTPException(status_code=404, detail="تم حذف الملف من الجهاز")
    if os.name == "nt":
        subprocess.Popen(["explorer", "/select,", str(fp)])
        return {"ok": True}
    return {"ok": False, "path": str(fp)}


def _is_safe_public_url(url: str) -> bool:
    """Block SSRF attempts targeting localhost or private LAN IPs."""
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


@app.get("/api/proxy-image")
async def api_proxy_image(url: str = Query(...)) -> Response:
    if not _is_safe_public_url(url):
        raise HTTPException(status_code=400, detail="Invalid URL")
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            resp = await client.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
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


# Serve PWA & Frontend
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
    app.mount("/icons", StaticFiles(directory=str(FRONTEND_DIR / "icons")), name="icons")


@app.get("/manifest.json")
async def manifest() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "manifest.json"), media_type="application/manifest+json")


@app.get("/sw.js")
async def service_worker() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "sw.js"), media_type="application/javascript")


@app.get("/styles.css")
async def styles_css() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "styles.css"), media_type="text/css")


@app.get("/app.js")
async def app_js() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "app.js"), media_type="application/javascript")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT") or os.environ.get("VELO_PORT") or "8765")
    host = os.environ.get("VELO_HOST", "0.0.0.0")  # nosec B104
    uvicorn.run("main:app", host=host, port=port, reload=False)
