import json
import shutil
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from asgiref.sync import async_to_sync
from celery import shared_task
from channels.layers import get_channel_layer
from django.conf import settings
import redis

from .local_recovery import saved_change
from local_changes import lock as recovery_lock
from core import DATA_ROOT

from core import (
    DRAFTS_ROOT, PREVIEW_MEDIA_ROOT,
    load_session, save_session, materialize_preview, execute_session, delete_entry, utc_iso,
)

def emit(payload):
    layer = get_channel_layer()
    if layer:
        async_to_sync(layer.group_send)("silo_desk_events", {"type": "desk.event", "payload": payload})

def _lock(name, timeout=900):
    client = redis.Redis.from_url(settings.REDIS_URL)
    return client.lock(f"silo-desk:{name}", timeout=timeout, blocking_timeout=15)


def _wait_preview_ready(url, timeout=25):
    deadline = time.time() + timeout
    last_error = ""
    while time.time() < deadline:
        try:
            req = Request(url, headers={"User-Agent": "SILO-Desk/1.10.0"})
            with urlopen(req, timeout=2) as response:
                if 200 <= int(getattr(response, "status", 200)) < 400:
                    return True
        except (URLError, HTTPError, TimeoutError, OSError) as exc:
            last_error = str(exc)
        time.sleep(0.25)
    raise RuntimeError(f"Exact preview did not become ready within {timeout}s: {last_error or url}")

@shared_task(bind=True, name="deskapp.tasks.preview_session")
def preview_session(self, session_id):
    emit({"type":"task","task_id":self.request.id,"state":"running","action":"preview","session_id":session_id})
    try:
        with recovery_lock(DATA_ROOT), _lock(f"session:{session_id}"):
            result = materialize_preview(load_session(session_id))
            _wait_preview_ready(result["preview_internal_url"])
            result.pop("preview_internal_url", None)
            data = load_session(session_id)
            data["preview"] = {
                "url": result.get("preview_url", ""),
                "path": result.get("preview_path", ""),
                "revision": result.get("preview_revision", ""),
                "ready_at": utc_iso(),
            }
            save_session(data)
        emit({"type":"task","task_id":self.request.id,"state":"success","action":"preview","session_id":session_id,"result":result})
        return result
    except Exception as exc:
        emit({"type":"task","task_id":self.request.id,"state":"failed","action":"preview","session_id":session_id,"error":str(exc)})
        raise

@shared_task(bind=True, name="deskapp.tasks.execute_session")
def execute_session_task(self, session_id, mode="post"):
    emit({"type":"task","task_id":self.request.id,"state":"running","action":"execute","session_id":session_id})
    try:
        with saved_change("Post or draft saved locally", ("content",), session_id), _lock("content-writes"), _lock(f"session:{session_id}"):
            result = execute_session(load_session(session_id), mode)
        emit({"type":"task","task_id":self.request.id,"state":"success","action":"execute","session_id":session_id,"result":result})
        return result
    except Exception as exc:
        emit({"type":"task","task_id":self.request.id,"state":"failed","action":"execute","session_id":session_id,"error":str(exc)})
        raise

@shared_task(bind=True, name="deskapp.tasks.delete_entry")
def delete_entry_task(self, relpath):
    emit({"type":"task","task_id":self.request.id,"state":"running","action":"delete"})
    try:
        with saved_change("Post or draft removed locally", ("content",)), _lock("content-writes"):
            result = delete_entry(relpath)
        emit({"type":"task","task_id":self.request.id,"state":"success","action":"delete","result":result})
        return result
    except Exception as exc:
        emit({"type":"task","task_id":self.request.id,"state":"failed","action":"delete","error":str(exc)})
        raise

@shared_task(name="deskapp.tasks.worker_heartbeat")
def worker_heartbeat():
    client = redis.Redis.from_url(settings.REDIS_URL)
    now = str(time.time())
    client.setex("silo-desk:worker-heartbeat", 15, now)
    return {"time": now}

@shared_task(name="deskapp.tasks.cleanup_stale_previews")
def cleanup_stale_previews():
    now = time.time()
    removed = 0
    if PREVIEW_MEDIA_ROOT.exists():
        for p in PREVIEW_MEDIA_ROOT.iterdir():
            if p.is_dir() and now - p.stat().st_mtime > 24 * 3600:
                shutil.rmtree(p, ignore_errors=True); removed += 1
    for p in DRAFTS_ROOT.glob("silo-desk-preview-*.md"):
        if now - p.stat().st_mtime > 24 * 3600:
            p.unlink(missing_ok=True); removed += 1
    return {"removed": removed}
