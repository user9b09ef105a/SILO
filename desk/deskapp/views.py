import json
import re
import shutil
import uuid
from pathlib import Path
from urllib.parse import unquote

from celery.result import AsyncResult
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt
from django.views.decorators.http import require_http_methods

from core import (
    MAX_UPLOAD_BYTES, SAFE_FILE_RE, PREVIEW_ORIGIN, BASEURL, clear_preview, default_fields,
    entry_to_session, load_session, media_kind, save_session,
    session_dir, bootstrap,
)
from .i18n import bundle, translate
from .agent_bridge import enqueue as enqueue_host_operation, get_operation, update_operation, claim_next, heartbeat as agent_heartbeat, agent_info as redis_agent_info, token_ok
from .tasks import preview_session, execute_session_task, delete_entry_task
from .local_recovery import journaled, require_idle_host
from local_changes import Journal, lock as recovery_lock


def _lang(request):
    value = request.COOKIES.get("silo_desk_lang", "en")
    return value if value in {"en", "fa"} else "en"


def _json_body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except Exception as exc:
        raise ValueError("Invalid JSON body.") from exc


def _error(exc, status=400):
    return JsonResponse({"error": str(exc)}, status=status)


@ensure_csrf_cookie
def index(request):
    lang = _lang(request)
    return render(request, "desk/index.jinja2", {
        "language": lang,
        "direction": "rtl" if lang == "fa" else "ltr",
        "i18n_json": json.dumps(bundle(lang), ensure_ascii=False),
        "t": lambda key: translate(key, lang),
        "preview_home": f"{PREVIEW_ORIGIN}{BASEURL}/",
        "theme_names": theme_names(),
    })


@require_http_methods(["POST"])
def set_language(request):
    try:
        data = _json_body(request)
        lang = str(data.get("lang") or "").lower()
        if lang not in {"en", "fa"}:
            raise ValueError("Unsupported UI language.")
        response = JsonResponse({"ok": True, "lang": lang})
        response.set_cookie("silo_desk_lang", lang, max_age=31536000, samesite="Strict")
        return response
    except ValueError as exc:
        return _error(exc)


def health(request):
    import time
    from django.conf import settings
    import redis
    redis_ok = False
    try:
        redis.Redis.from_url(settings.REDIS_URL, socket_timeout=1).ping(); redis_ok = True
    except Exception:
        pass
    return JsonResponse({"ok": True, "redis": redis_ok, "time": time.time(), "stack": "django-channels-celery"})


def bootstrap_view(request):
    data = bootstrap()
    from django.conf import settings
    import redis
    worker_ok = False
    try:
        client = redis.Redis.from_url(settings.REDIS_URL, socket_timeout=1)
        client.ping(); redis_ok = True
        worker_ok = bool(client.get("silo-desk:worker-heartbeat"))
    except Exception:
        redis_ok = False
    data["runtime"] = {"django": True, "jinja": True, "channels": True, "redis": redis_ok, "celery": worker_ok, "websocket": "/ws/desk/"}
    try:
        data["agent"] = redis_agent_info()
    except Exception:
        data["agent"] = {"running": False}
    from core import read_release_metadata
    data["release"] = read_release_metadata()
    data["ui_language"] = _lang(request)
    return JsonResponse(data, json_dumps_params={"ensure_ascii": False})


@require_http_methods(["POST"])
def sessions(request):
    try:
        req = _json_body(request)
        rel = str(req.get("entry_path") or "").strip()
        if rel:
            data = entry_to_session(rel)
        else:
            sid = uuid.uuid4().hex
            data = {"id": sid, "created_at": __import__('core').utc_iso(), "updated_at": __import__('core').utc_iso(), "fields": default_fields(), "body": "", "media": [], "target": {}}
            save_session(data)
        return JsonResponse(data, status=201, json_dumps_params={"ensure_ascii": False})
    except FileNotFoundError as exc:
        return _error(exc, 404)
    except Exception as exc:
        return _error(exc)


@require_http_methods(["GET", "PUT", "DELETE"])
@journaled('Private workspace edit', session=True)
def session_detail(request, session_id):
    try:
        if request.method == "GET":
            return JsonResponse(load_session(session_id), json_dumps_params={"ensure_ascii": False})
        if request.method == "DELETE":
            clear_preview(session_id)
            shutil.rmtree(session_dir(session_id), ignore_errors=True)
            return JsonResponse({"ok": True})
        data = load_session(session_id)
        req = _json_body(request)
        fields = req.get("fields") or {}
        if not isinstance(fields, dict):
            raise ValueError("fields must be an object.")
        clean = default_fields(); clean.update(fields)
        clean["related_ids"] = list(fields.get("related_ids") or [])
        clean["tags"] = list(fields.get("tags") or [])
        data["fields"] = clean
        data["body"] = str(req.get("body") or "")
        if bool(req.get("explicit_save")):
            data["workspace_saved_at"] = __import__('core').utc_iso()
        save_session(data)
        return JsonResponse(data, json_dumps_params={"ensure_ascii": False})
    except FileNotFoundError as exc:
        return _error(exc, 404)
    except Exception as exc:
        return _error(exc)


@require_http_methods(["POST"])
@journaled('Private reference added', session=True)
def session_external(request, session_id):
    try:
        data = load_session(session_id)
        req = _json_body(request)
        url = str(req.get("url") or "").strip()
        if not re.match(r"^https?://", url, re.I):
            raise ValueError("External media/reference URL must start with http:// or https://")
        requested_kind = str(req.get("kind") or "").strip().lower()
        if requested_kind and requested_kind not in {"image","audio","video","document","link"}:
            raise ValueError("External item kind must be image, audio, video, document or link.")
        item = {"id": uuid.uuid4().hex[:12], "name": url, "kind": requested_kind or media_kind(url), "path": url, "source": "external", "external": True, "caption": str(req.get("caption") or "").strip(), "role": ""}
        data.setdefault("media", []).append(item); save_session(data)
        return JsonResponse(item, status=201, json_dumps_params={"ensure_ascii": False})
    except Exception as exc:
        return _error(exc)


@require_http_methods(["POST"])
@journaled('Private attachment uploaded', session=True)
def session_upload(request, session_id):
    try:
        data = load_session(session_id)
        original = unquote(request.GET.get("filename", "")).strip()
        if not original: raise ValueError("Upload filename is required.")
        length = int(request.META.get("CONTENT_LENGTH", "0") or 0)
        if length < 1: raise ValueError("Upload is empty.")
        if length > MAX_UPLOAD_BYTES: raise ValueError(f"Upload exceeds SILO Desk {MAX_UPLOAD_BYTES/1024/1024:.0f} MB per-file limit.")
        safe_name = SAFE_FILE_RE.sub("-", Path(original).name).strip(".-") or "media.bin"
        mid = uuid.uuid4().hex[:12]; stored = f"{mid}-{safe_name}"
        udir = session_dir(session_id) / "uploads"; udir.mkdir(parents=True, exist_ok=True)
        dest = udir / stored
        raw = request.body
        written = len(raw)
        if written > MAX_UPLOAD_BYTES:
            raise ValueError("Upload exceeded limit while receiving request body.")
        if written != length:
            raise ValueError("Upload ended before Content-Length bytes were received.")
        dest.write_bytes(raw)
        item = {"id":mid,"name":original,"stored_name":stored,"kind":media_kind(original),"source":"upload","external":False,"size":written}
        data.setdefault("media", []).append(item); save_session(data)
        return JsonResponse(item, status=201, json_dumps_params={"ensure_ascii": False})
    except Exception as exc:
        return _error(exc)


@require_http_methods(["PUT", "DELETE"])
@journaled('Private attachment edited or removed', session=True)
def session_media(request, session_id, media_id):
    try:
        data = load_session(session_id)
        found = next((x for x in data.get("media") or [] if x.get("id") == media_id), None)
        if not found: return _error("Media item not found.", 404)
        if request.method == "PUT":
            req = _json_body(request)
            if "kind" in req:
                kind = str(req.get("kind") or "").lower()
                if kind not in {"image","audio","video","document","link"}:
                    raise ValueError("Media kind must be image, audio, video, document or link.")
                found["kind"] = kind
            if "caption" in req:
                found["caption"] = str(req.get("caption") or "").strip()
            if req.get("role") == "cover":
                for item in data.get("media") or []:
                    if item.get("kind") == "image": item["role"] = ""
                found["role"] = "cover" if found.get("kind") == "image" and not found.get("external") else ""
            elif "role" in req:
                found["role"] = ""
            if "position" in req:
                media = list(data.get("media") or [])
                media = [x for x in media if x.get("id") != media_id]
                pos = max(0, min(int(req.get("position") or 0), len(media)))
                media.insert(pos, found)
                data["media"] = media
            save_session(data)
            return JsonResponse(found, json_dumps_params={"ensure_ascii": False})
        data["media"] = [x for x in data.get("media") or [] if x.get("id") != media_id]
        if found.get("source") == "upload":
            p = session_dir(session_id) / "uploads" / found.get("stored_name", "")
            if p.exists(): p.unlink()
        save_session(data)
        return JsonResponse({"ok": True})
    except Exception as exc:
        return _error(exc)


@require_http_methods(["POST", "DELETE"])
def session_preview(request, session_id):
    try:
        session = load_session(session_id)
        if request.method == "DELETE":
            from core import DATA_ROOT
            with recovery_lock(DATA_ROOT):
                clear_preview(session_id)
            return JsonResponse({"ok": True, "action": "clear_preview"})
        if not str((session.get("fields") or {}).get("title") or "").strip():
            raise ValueError("An article title is required for article preview; use Execute for website settings.")
        task = preview_session.delay(session_id)
        return JsonResponse({"task_id": task.id, "state": "queued", "action": "preview"}, status=202)
    except Exception as exc:
        return _error(exc)


@require_http_methods(["POST"])
def session_execute(request, session_id):
    try:
        req = _json_body(request); mode = str(req.get("mode") or "post")
        if mode not in {"post","draft"}: raise ValueError("Mode must be post or draft.")
        session = load_session(session_id)
        if not str((session.get("fields") or {}).get("title") or "").strip():
            raise ValueError("An article title is required to prepare a post; website settings use Execute.")
        task = execute_session_task.delay(session_id, mode)
        return JsonResponse({"task_id": task.id, "state": "queued", "action": "execute", "mode": mode}, status=202)
    except Exception as exc:
        return _error(exc)


def task_status(request, task_id):
    result = AsyncResult(task_id)
    state = result.state.lower()
    payload = {"task_id": task_id, "state": state}
    if result.successful(): payload["result"] = result.result
    elif result.failed(): payload["error"] = str(result.result)
    return JsonResponse(payload, json_dumps_params={"ensure_ascii": False})


@require_http_methods(["POST"])
def delete_entry(request):
    try:
        req = _json_body(request)
        if req.get("confirm") != "DELETE": raise ValueError("Deletion requires exact confirmation: DELETE")
        task = delete_entry_task.delay(str(req.get("relpath") or ""))
        return JsonResponse({"task_id": task.id, "state": "queued", "action":"delete"}, status=202)
    except Exception as exc:
        return _error(exc)


@require_http_methods(["POST"])
def operations(request):
    try:
        req = _json_body(request); action = str(req.get("action") or ""); confirmation = str(req.get("confirm") or "")
        required = {"execute_release":"EXECUTE RELEASE","prepare_pr":"PUBLISH","finalize_pr":"MERGE","cancel_pr":"CANCEL","sync_public_source":"SYNC PUBLISHED SOURCE"}.get(action)
        if required and confirmation != required: raise ValueError(f"{action} requires exact confirmation: {required}")
        message = str(req.get("message") or "")
        if action == 'sync_public_source':
            message = ''
        from core import DATA_ROOT
        from soundtrack import lock
        with recovery_lock(DATA_ROOT), lock(DATA_ROOT):
            op = enqueue_host_operation(action, message, req.get("review_tree", ""), req.get("review_base", ""))
        _emit_operation(op)
        return JsonResponse(op, status=202)
    except Exception as exc:
        return _error(exc)


def operation_status(request, operation_id):
    try:
        data = get_operation(operation_id)
        if not data: return _error("Operation not found.", 404)
        return JsonResponse(data, json_dumps_params={"ensure_ascii": False})
    except Exception as exc:
        return _error(exc, 500)


def _agent_authorized(request):
    return token_ok(request.headers.get("X-SILO-Desk-Agent", ""))


def _emit_operation(data):
    from asgiref.sync import async_to_sync
    from channels.layers import get_channel_layer
    layer = get_channel_layer()
    if layer:
        async_to_sync(layer.group_send)("silo_desk_events", {"type":"desk.event", "payload":{"type":"operation", "operation_id":data.get("id"), **data}})


@csrf_exempt
@require_http_methods(["POST"])
def host_heartbeat(request):
    if not _agent_authorized(request): return _error("Unauthorized host agent.", 403)
    try:
        data = agent_heartbeat(_json_body(request))
        return JsonResponse(data)
    except Exception as exc:
        return _error(exc, 500)


@csrf_exempt
@require_http_methods(["POST"])
def host_next_job(request):
    if not _agent_authorized(request): return _error("Unauthorized host agent.", 403)
    try:
        from core import DATA_ROOT
        try:
            with recovery_lock(DATA_ROOT, blocking=False):
                job = claim_next()
        except BlockingIOError:
            job = None  # Do not claim a job after the host HTTP poll times out.
        if job: _emit_operation(job)
        return JsonResponse({"job": job}, json_dumps_params={"ensure_ascii": False})
    except Exception as exc:
        return _error(exc, 500)


@csrf_exempt
@require_http_methods(["POST"])
def host_job_update(request, operation_id):
    if not _agent_authorized(request): return _error("Unauthorized host agent.", 403)
    try:
        req = _json_body(request)
        state = str(req.get("state") or "")
        if state not in {"running", "success", "failed"}: raise ValueError("Invalid host operation state.")
        patch = {"state": state, "log": str(req.get("log") or ""), "error": str(req.get("error") or "")}
        if state == "running": patch["started_at"] = req.get("started_at") or __import__('time').time()
        if state in {"success","failed"}: patch["finished_at"] = req.get("finished_at") or __import__('time').time()
        data = update_operation(operation_id, patch)
        _emit_operation(data)
        return JsonResponse(data, json_dumps_params={"ensure_ascii": False})
    except FileNotFoundError as exc:
        return _error(exc, 404)
    except Exception as exc:
        return _error(exc)


@require_http_methods(['GET', 'POST'])
@journaled('Identity and appearance saved', ('identity',))
def profile_editor(request):
    from core import REPO
    from profile_editor import read_profile, save_profile
    try:
        if request.method == 'GET':
            data = read_profile(REPO)
            return JsonResponse(data)
        values = json.loads(request.POST.get('profile', '{}'))
        if request.POST.get('confirm') != 'SAVE LOCAL':
            raise ValueError('Explicit local save confirmation required.')
        from core import DATA_ROOT
        from soundtrack import lock
        with lock(DATA_ROOT):
            result = save_profile(REPO, values, request.FILES, MAX_UPLOAD_BYTES)
        return JsonResponse(result)
    except (ValueError, OSError, TypeError) as exc:
        return _error(exc)

@require_http_methods(['GET', 'POST'])
@journaled('Website settings saved', ('website',))
def public_studio(request):
    from core import REPO
    from public_studio import read, save
    try:
        if request.method == 'GET':
            return JsonResponse(read(REPO))
        if request.POST.get('confirm') != 'SAVE PUBLIC SETTINGS LOCALLY':
            raise ValueError('Explicit local save confirmation required.')
        from core import DATA_ROOT
        from soundtrack import lock
        with lock(DATA_ROOT):
            return JsonResponse(save(REPO,json.loads(request.POST.get('settings','{}')),request.FILES))
    except (ValueError, OSError, TypeError, KeyError) as exc:
        return _error(exc)

@require_http_methods(['GET', 'POST'])
@journaled('Soundtrack changed', ('audio',))
def soundtrack(request):
    from core import REPO, DATA_ROOT
    from soundtrack import tracks, upload, remove, lock
    try:
        with lock(DATA_ROOT):
            if request.method == 'GET':
                return JsonResponse({'tracks': tracks(REPO)})
            if request.POST.get('confirm') != 'SAVE PUBLIC AUDIO LOCALLY':
                raise ValueError('Explicit local save confirmation required.')
            action=request.POST.get('action')
            if action=='upload':
                if 'track' not in request.FILES:
                    raise ValueError('Choose an MP3 file.')
                result=upload(REPO,request.FILES['track'])
            elif action=='remove':
                result=remove(REPO,request.POST.get('name'))
            else:
                raise ValueError('Unknown audio operation.')
            return JsonResponse({'tracks':result})
    except (ValueError,OSError) as exc:
        return _error(exc)

@require_http_methods(['GET', 'POST'])
@journaled('Space catalog or media changed', ('space',))
def space_studio(request):
    from core import REPO, DATA_ROOT
    import space_studio as studio
    from soundtrack import lock
    try:
        with lock(DATA_ROOT):
            if request.method == 'GET':
                return JsonResponse(studio.result(REPO))
            if request.POST.get('confirm') != 'SAVE PUBLIC SPACE LOCALLY':
                raise ValueError('Explicit local save confirmation required.')
            action=request.POST.get('action')
            if action=='save':
                data=studio.save(REPO,json.loads(request.POST.get('catalog','{}')),request.POST.get('revision'))
            elif action=='upload':
                data=studio.upload(REPO,request.FILES['media'])
            elif action=='remove':
                data=studio.remove_media(REPO,request.POST.get('name'))
            else:
                raise ValueError('Unknown Space operation.')
            return JsonResponse(data)
    except (ValueError,OSError,TypeError,KeyError) as exc:
        return _error(exc)


@require_http_methods(['GET', 'POST'])
@journaled('Historical change prepared', ('history',))
def publication_history(request):
    """Owner-local history. No network Git mutations; existing CSRF protection applies."""
    from core import REPO, DATA_ROOT
    import publication_history as history
    from .agent_bridge import client, QUEUE_KEY
    from .tasks import _lock
    from soundtrack import lock
    try:
        if request.method == 'POST':
            # Refuse while any publication job is active or queued; failure to inspect Redis fails closed.
            with lock(DATA_ROOT), _lock('content-writes'):
                agent = redis_agent_info()
                if agent.get('busy') or client().llen(QUEUE_KEY):
                    raise ValueError('A host operation is active or queued. Finish it first.')
                return JsonResponse(history.prepare(REPO, _json_body(request)))
        ref = request.GET.get('commit')
        path = request.GET.get('path')
        if ref and path is not None:
            key=request.GET.get('key')
            item={'key':key,'id':request.GET.get('id') or None} if key is not None else None
            result = history.file_detail(REPO, ref, path, item)
        elif ref:
            result = history.detail(REPO, ref, request.GET.get('offset',0), request.GET.get('manifest')=='1')
        else:
            result = history.ledger(REPO, request.GET.get('offset',0), query=request.GET.get('q',''))
        response=JsonResponse(result, json_dumps_params={'ensure_ascii':False})
        if ref and path is None and request.GET.get('manifest')=='1':
            response['Content-Disposition']='attachment; filename="silo-release-'+result['commit'][:12]+'.json"'
        return response
    except (ValueError, OSError, TypeError, KeyError, AttributeError, __import__('subprocess').SubprocessError) as exc:
        return _error(exc)
    except Exception:
        return _error('History operation could not complete. Check the Desk and Redis logs.', 503)


@require_http_methods(['GET', 'POST'])
def local_changes(request):
    from core import REPO, DATA_ROOT, clear_preview
    try:
        with recovery_lock(DATA_ROOT):
            journal=Journal(REPO,DATA_ROOT)
            if request.method=='GET':
                return JsonResponse(journal.list(),json_dumps_params={'ensure_ascii':False})
            req=_json_body(request)
            if req.get('confirm')!='DISCARD LOCAL CHANGES':
                raise ValueError('Explicit local discard confirmation required.')
            require_idle_host()
            result=journal.undo(req.get('ids'))
            # Exact previews are disposable; restored session content must be rebuilt.
            result['warnings']=[]
            for sid in result['sessions']:
                try: clear_preview(sid)
                except OSError: result['warnings'].append('An old exact preview could not be cleared. Rebuild the preview before review.')
            return JsonResponse(result)
    except Exception as exc:
        return _error(exc,409)


def theme_names():
    from core import REPO
    from profile_editor import read_profile
    data=read_profile(REPO)
    return {k:data.get('theme_'+k+'_name') or v for k,v in {'ocean':'Ocean','light':'Mist','forest':'Heritage Forest'}.items()}

@require_http_methods(["GET"])
def lifecycle_exposure(request):
    from core import REPO, DATA_ROOT
    from lifecycle import exposure
    try:
        with recovery_lock(DATA_ROOT):
            require_idle_host()
            return JsonResponse(exposure(REPO),json_dumps_params={'ensure_ascii':False})
    except Exception as exc: return _error(exc,409)

def _state_root():
    import os
    root=Path(os.environ.get('SILO_LIFECYCLE_ROOT','/lifecycle'))
    if not root.is_dir() or root.is_symlink(): raise ValueError('Lifecycle storage unavailable; start Desk with the workspace controller.')
    return root

def _state_name(value,zip_only=False):
    from lifecycle import valid
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,100}',value):raise ValueError('Use a simple filename or directory name.')
    valid(value)
    if zip_only and not value.lower().endswith('.zip'):raise ValueError('Package filename must end in .zip.')
    return value

def _state_path(value,zip_only=False):
    path=_state_root()/_state_name(value,zip_only)
    if path.is_symlink():raise ValueError('Links are not accepted.')
    return path

@require_http_methods(["GET","POST"])
def lifecycle_state(request):
    from core import REPO, DATA_ROOT
    from lifecycle import snapshot,verify,compare,prepare,GROUPS
    try:
        if request.method=='GET':
            return JsonResponse({'packages':[{'name':p.name,'bytes':p.stat().st_size} for p in sorted(_state_root().glob('*.zip')) if p.is_file() and not p.is_symlink()]})
        req=_json_body(request)
        if not isinstance(req,dict):raise ValueError('Invalid request.')
        action=req.get('action')
        with recovery_lock(DATA_ROOT):
            require_idle_host()
            package=_state_path(req.get('package'),True)
            if action=='export':
                if req.get('confirm')!='EXPORT PRIVATE STATE':raise ValueError('Confirm private export first.')
                result=snapshot(REPO,package);result={k:v for k,v in result.items() if k!='files'}|{'count':len(result['files']),'package':package.name}
            elif action=='verify':result=verify(package)
            elif action=='compare':result=compare(package,_state_path(req.get('second'),True))
            elif action in ('restore','baseline'):
                if req.get('confirm')!='PREPARE ISOLATED STATE':raise ValueError('Confirm isolated restoration first.')
                groups=req.get('groups',list(GROUPS));excluded=req.get('exclude',[])
                if not isinstance(groups,list) or not all(isinstance(x,str) for x in groups) or not isinstance(excluded,list) or not all(isinstance(x,str) for x in excluded):raise ValueError('Invalid selection.')
                base=_state_path(req['base'],True) if req.get('base') else None
                result=prepare(package,_state_path(req.get('destination')),groups,base,action=='baseline',excluded)
            else:raise ValueError('Unknown lifecycle action.')
        return JsonResponse(result,json_dumps_params={'ensure_ascii':False})
    except Exception as exc:return _error(exc,409)

@require_http_methods(["GET"])
def lifecycle_download(request, name):
    from django.http import FileResponse
    try:
        path=_state_path(name,True)
        if not path.is_file():raise ValueError('Package not found.')
        response=FileResponse(path.open('rb'),as_attachment=True,filename=path.name)
        response['Cache-Control']='no-store'
        return response
    except Exception as exc:return _error(exc,404)
