"""Django/Celery integration for the local-only recovery journal."""
from contextlib import contextmanager
from functools import wraps
import json
from django.http import JsonResponse
from core import REPO, DATA_ROOT
from local_changes import Journal, lock
from .agent_bridge import client, QUEUE_KEY, OP_PREFIX, agent_info


def require_idle_host():
    r=client()
    if agent_info().get('busy') or r.llen(QUEUE_KEY):
        raise ValueError('Finish the queued or active host operation first.')
    # Covers the gap between claiming a job and the next busy heartbeat.
    for key in r.scan_iter(match=OP_PREFIX+'*'):
        raw=r.get(key)
        if raw and json.loads(raw).get('state') in ('queued','claimed','running'):
            raise ValueError('A host operation is queued or active. Finish it first.')


@contextmanager
def saved_change(label, scopes=(), sid=None):
    with lock(DATA_ROOT):
        if scopes: require_idle_host()
        with Journal(REPO,DATA_ROOT).record(label,scopes,sid):
            yield


def journaled(label, scopes=(), session=False, methods=('POST','PUT','DELETE')):
    def decorate(fn):
        @wraps(fn)
        def view(request,*args,**kwargs):
            if request.method not in methods: return fn(request,*args,**kwargs)
            sid=kwargs.get('session_id') if session else None
            try:
                with saved_change(label,scopes,sid):
                    return fn(request,*args,**kwargs)
            except Exception as exc:
                return JsonResponse({'error':str(exc)},status=409)
        return view
    return decorate
