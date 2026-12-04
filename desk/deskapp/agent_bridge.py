import hmac
import json
import time
import uuid

import redis
from django.conf import settings

QUEUE_KEY = "silo-desk:host:queue"
HEARTBEAT_KEY = "silo-desk:host:heartbeat"
OP_PREFIX = "silo-desk:host:op:"
OP_TTL = 7 * 24 * 3600


def client():
    return redis.Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_timeout=2)


def token_ok(value: str) -> bool:
    expected = str(getattr(settings, "SILO_DESK_AGENT_TOKEN", "") or "")
    value = str(value or "")
    return bool(expected) and bool(value) and hmac.compare_digest(expected, value)


def _key(operation_id: str) -> str:
    return OP_PREFIX + operation_id


def enqueue(action: str, message: str = "", review_tree: str = "", review_base: str = "") -> dict:
    if action not in {"execute_release", "preflight", "prepare_pr", "finalize_pr", "cancel_pr", "sync_public_source"}:
        raise ValueError("Unknown host operation.")
    if action in {"execute_release", "prepare_pr", "finalize_pr"}:
        from core import validate_review_identity
        review_tree, review_base = validate_review_identity(review_tree, review_base)
    else:
        review_tree = review_base = ""
    operation_id = uuid.uuid4().hex
    now = time.time()
    payload = {
        "id": operation_id,
        "action": action,
        "message": str(message or "").strip(),
        "review_tree": review_tree,
        "review_base": review_base,
        "state": "queued",
        "created_at": now,
        "updated_at": now,
        "log": "",
        "error": "",
    }
    r = client()
    r.setex(_key(operation_id), OP_TTL, json.dumps(payload, ensure_ascii=False))
    r.rpush(QUEUE_KEY, operation_id)
    return payload


def get_operation(operation_id: str):
    raw = client().get(_key(operation_id))
    return json.loads(raw) if raw else None


def update_operation(operation_id: str, patch: dict) -> dict:
    r = client()
    raw = r.get(_key(operation_id))
    if not raw:
        raise FileNotFoundError("Operation not found.")
    data = json.loads(raw)
    for key in ("state", "log", "error", "started_at", "finished_at"):
        if key in patch:
            data[key] = patch[key]
    data["updated_at"] = time.time()
    r.setex(_key(operation_id), OP_TTL, json.dumps(data, ensure_ascii=False))
    return data


def claim_next():
    r = client()
    for _ in range(50):
        operation_id = r.lpop(QUEUE_KEY)
        if not operation_id:
            return None
        raw = r.get(_key(operation_id))
        if not raw:
            continue
        data = json.loads(raw)
        if data.get("state") != "queued":
            continue
        data["state"] = "claimed"
        data["claimed_at"] = time.time()
        data["updated_at"] = time.time()
        r.setex(_key(operation_id), OP_TTL, json.dumps(data, ensure_ascii=False))
        return data
    return None


def heartbeat(payload: dict) -> dict:
    data = {
        "epoch": time.time(),
        "pid": payload.get("pid"),
        "busy": bool(payload.get("busy")),
        "operation": str(payload.get("operation") or ""),
    }
    client().setex(HEARTBEAT_KEY, 900 if data["busy"] else 10, json.dumps(data, ensure_ascii=False))
    data["running"] = True
    return data


def agent_info() -> dict:
    raw = client().get(HEARTBEAT_KEY)
    if not raw:
        return {"running": False}
    try:
        data = json.loads(raw)
        data["running"] = (time.time() - float(data.get("epoch") or 0)) < (900 if data.get("busy") else 10)
        return data
    except Exception:
        return {"running": False}
