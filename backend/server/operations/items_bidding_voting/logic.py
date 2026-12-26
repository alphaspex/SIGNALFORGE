import uuid
import time
from collections import deque
from datetime import datetime, timezone

OUTBOUND_BRIDGES = {
    "db/rooms": ["get_room", "lazy_expire"],
    "db/participants": ["get_by_session", "get_by_id_in_room"],
    "db/items": ["create_item", "get_by_id_in_room", "remove_item", "list_by_room"],
    "db/bids": ["place_bid_atomic", "list_by_room"],
    "db/votes": ["cast_vote", "list_by_room"],
    "db/audit_events": ["append_event"],
    "db/finalizations": ["compute_and_store", "get_by_room"],
}

ALLOWED_CALLERS = []

ROUTES = {
    "create_item": {"action": "create_item", "method": "POST"},
    "remove_item": {"action": "remove_item", "method": "DELETE"},
    "place_bid": {"action": "place_bid", "method": "POST"},
    "cast_vote": {"action": "cast_vote", "method": "POST"},
}

RULES = {
    "create_item": {
        "auth": "session_token required via header X-Session-Token (headers dict or top-level, case-insensitive, precedence) or body session_token; participant must belong to room else 401",
        "roles": ["owner", "moderator", "participant"],
        "phase": ["draft", "bidding"],
        "validation": "title trimmed 1-120 required; description optional str <=1000 default ''; category optional str <=60 default ''; base_cost required int >=0; max_bid optional int >=base_cost",
        "rate_limit": None,
        "lazy_expire": True,
    },
    "remove_item": {
        "auth": "session_token required via header X-Session-Token (headers dict or top-level, case-insensitive, precedence) or body session_token; participant must belong to room else 401",
        "roles": ["owner", "moderator"],
        "phase": "not closed/finalized/finalization and no finalization row",
        "validation": "item_id required; item must exist in room and not be removed",
        "rate_limit": None,
        "lazy_expire": True,
    },
    "place_bid": {
        "auth": "session_token required via header X-Session-Token (headers dict or top-level, case-insensitive, precedence) or body session_token; participant must belong to room else 401",
        "roles": ["owner", "moderator", "participant"],
        "phase": ["bidding"],
        "validation": "amount required int >0",
        "rate_limit": "60/min/session",
        "lazy_expire": True,
    },
    "cast_vote": {
        "auth": "session_token required via header X-Session-Token (headers dict or top-level, case-insensitive, precedence) or body session_token; participant must belong to room else 401",
        "roles": ["owner", "moderator", "participant"],
        "phase": ["voting"],
        "validation": "no body required; extra fields ignored",
        "rate_limit": "60/min/session",
        "lazy_expire": True,
    },
}

_rate_store = {}


def now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _err(code, error, message):
    return {"code": code, "error": error, "message": message}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _session_token(inputs):
    if not isinstance(inputs, dict):
        return None
    tok = inputs.get("session_token")
    if isinstance(tok, str) and tok.strip():
        return tok.strip()
    tok2 = inputs.get("X-Session-Token")
    if isinstance(tok2, str) and tok2.strip():
        return tok2.strip()
    headers = inputs.get("headers")
    if isinstance(headers, dict):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == "x-session-token":
                if isinstance(v, str) and v.strip():
                    return v.strip()
    return None


def _unwrap(result, *keys):
    if isinstance(result, dict):
        for k in keys:
            if k in result and result[k] is not None:
                return result[k]
    return result


def _participant_from(result):
    if not isinstance(result, dict):
        return None
    nested = result.get("participant")
    participant = nested if isinstance(nested, dict) else result
    merged = dict(participant) if isinstance(participant, dict) else {}
    fields = ("id", "room_id", "role", "session_token", "display_name")
    aliases = {"id": ("participant_id",)}
    for field in fields:
        value = merged.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            fallback = result.get(field)
            if fallback is None or (isinstance(fallback, str) and not fallback.strip()):
                for alias in aliases.get(field, ()):
                    if alias in result:
                        fallback = result.get(alias)
                        break
            if fallback is not None and not (isinstance(fallback, str) and not fallback.strip()):
                merged[field] = fallback
    if not any(merged.get(f) is not None and not (isinstance(merged.get(f), str) and not merged.get(f).strip()) for f in fields):
        return None
    return merged


def _room_from(result):
    if isinstance(result, dict):
        if isinstance(result.get("room"), dict):
            return result.get("room")
        if "id" in result or "phase" in result or "room_id" in result:
            return result
    return None


def _downstream_error(result):
    if isinstance(result, dict):
        code = result.get("code")
        err = result.get("error")
        if err:
            c = code if _is_int(code) and code >= 400 else None
            msg = result.get("message") or str(err)
            return (c, str(err), str(msg))
        if _is_int(code) and code >= 400:
            return (code, "conflict" if code == 409 else "invalid_request", str(result.get("message") or "downstream error"))
    return None


def _map_downstream_error(result, default_code=409):
    info = _downstream_error(result)
    if not info:
        return None
    code, err, msg = info
    if code in (400, 401, 403, 404, 409, 429):
        return _err(code, err, msg)
    # Infer from text
    low = (err + " " + msg).lower()
    if "not_found" in low or "not found" in low or "lookup" in low:
        return _err(404, err if err != "conflict" else "not_found", msg)
    return _err(default_code, err, msg)


def _audit(transport, room, participant, event_type, details, now):
    try:
        room_id = None
        if isinstance(room, dict):
            room_id = room.get("room_id") or room.get("id")
        if not room_id and isinstance(details, dict):
            room_id = details.get("room_id")
        pid = participant.get("id") if isinstance(participant, dict) else None
        pname = participant.get("display_name") if isinstance(participant, dict) else None
        transport["call_db"]("db/audit_events", "append_event", {
            "room_id": room_id,
            "actor_participant_id": pid,
            "actor_display_name": pname,
            "event_type": event_type,
            "details": details if isinstance(details, dict) else {},
            "created_at": now,
        })
    except Exception:
        pass


def _rate_limited(token):
    if not token:
        return False
    now = time.monotonic()
    dq = _rate_store.get(token)
    if dq is None:
        dq = deque()
        _rate_store[token] = dq
    while dq and now - dq[0] > 60:
        dq.popleft()
    if len(dq) >= 60:
        return True
    dq.append(now)
    return False


def _auth_room(transport, inputs, room_id):
    now = now_iso()
    token = _session_token(inputs)
    if not token or (isinstance(token, str) and not token.strip()):
        return _err(401, "unauthorized", "session token required")
    try:
        pres = transport["call_db"]("db/participants", "get_by_session", {"session_token": token})
    except Exception:
        return _err(401, "unauthorized", "invalid session")
    if isinstance(pres, dict):
        code = pres.get("code")
        if pres.get("error") or (_is_int(code) and code >= 400):
            return _err(401, "unauthorized", "invalid session")
    participant = _participant_from(pres)
    if not participant:
        return _err(401, "unauthorized", "invalid session")
    pid = participant.get("id")
    if pid is None or (isinstance(pid, str) and not pid.strip()):
        return _err(401, "unauthorized", "invalid session")
    proom = participant.get("room_id")
    if proom is None or (isinstance(proom, str) and not proom.strip()):
        return _err(401, "unauthorized", "invalid session")
    if not isinstance(proom, str) or not isinstance(room_id, str):
        return _err(401, "unauthorized", "invalid session")
    if proom.strip() != room_id.strip():
        return _err(401, "unauthorized", "participant does not belong to this room")
    if isinstance(pid, str):
        participant["id"] = pid.strip()
    participant["room_id"] = proom.strip()
    try:
        rres = transport["call_db"]("db/rooms", "get_room", {"room_id": room_id})
    except Exception:
        return _err(404, "not_found", "room not found")
    room = _room_from(rres)
    if not room:
        return _err(404, "not_found", "room not found")
    return (participant, room, now)


def _lazy_expire(transport, room_id, now, participant=None, room=None):
    expired_flag = False
    fresh_room = room
    try:
        result = transport["call_db"]("db/rooms", "lazy_expire", {"room_id": room_id, "now": now})
    except Exception:
        result = None
    if isinstance(result, dict):
        if isinstance(result.get("expired"), bool):
            expired_flag = result.get("expired")
        r = _room_from(result)
        if r:
            fresh_room = r
            if isinstance(r.get("expired"), bool) and r.get("expired"):
                expired_flag = True
    # Re-fetch if needed to get fresh phase
    if not fresh_room or (isinstance(fresh_room, dict) and "phase" not in fresh_room):
        try:
            rres = transport["call_db"]("db/rooms", "get_room", {"room_id": room_id})
            r2 = _room_from(rres)
            if r2:
                fresh_room = r2
        except Exception:
            pass
    phase = fresh_room.get("phase") if isinstance(fresh_room, dict) else None
    phase_expired = phase in ("closed", "finalized", "finalization")
    is_expired = bool(expired_flag or phase_expired)
    if expired_flag:
        try:
            transport["call_db"]("db/finalizations", "compute_and_store", {"room_id": room_id, "now": now, "action": "compute_and_store"})
        except Exception:
            pass
        _audit(transport, fresh_room or room or {"room_id": room_id}, participant, "room_expired", {"room_id": room_id}, now)
    return (is_expired, fresh_room)


def _check_role(participant, allowed):
    role = participant.get("role") if isinstance(participant, dict) else None
    return role in allowed


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return _err(400, "invalid_request", "invalid inputs")
    action = inputs.get("action")
    room_id = inputs.get("room_id")
    if action not in ("create_item", "remove_item", "place_bid", "cast_vote"):
        return _err(400, "invalid_request", "unknown action")
    if not room_id or not isinstance(room_id, str):
        return _err(400, "invalid_request", "room_id required")
    auth = _auth_room(transport, inputs, room_id)
    if isinstance(auth, dict):
        return auth
    participant, room, now = auth
    expired, fresh_room = _lazy_expire(transport, room_id, now, participant=participant, room=room)
    if isinstance(fresh_room, dict) and fresh_room:
        room = fresh_room
    if expired:
        return _err(409, "conflict", "room expired or closed")
    token = _session_token(inputs)
    if action == "create_item":
        return _create_item(transport, inputs, participant, room, now)
    if action == "remove_item":
        return _remove_item(transport, inputs, participant, room, now)
    if action == "place_bid":
        return _place_bid(transport, inputs, participant, room, now, token)
    if action == "cast_vote":
        return _cast_vote(transport, inputs, participant, room, now, token)
    return _err(400, "invalid_request", "unknown action")


def _create_item(transport, inputs, participant, room, now):
    room_id = inputs.get("room_id")
    if not _check_role(participant, ("owner", "moderator", "participant")):
        return _err(403, "forbidden", "role not allowed")
    phase = room.get("phase") if isinstance(room, dict) else None
    if phase not in ("draft", "bidding"):
        return _err(409, "conflict", "room phase does not allow item creation")
    title_raw = inputs.get("title")
    if not isinstance(title_raw, str):
        return _err(400, "invalid_request", "title required")
    title = title_raw.strip()
    if len(title) < 1 or len(title) > 120:
        return _err(400, "invalid_request", "title must be 1-120 characters")
    description = inputs.get("description", "")
    if description is None:
        description = ""
    if not isinstance(description, str) or len(description) > 1000:
        return _err(400, "invalid_request", "description must be a string up to 1000 characters")
    category = inputs.get("category", "")
    if category is None:
        category = ""
    if not isinstance(category, str) or len(category) > 60:
        return _err(400, "invalid_request", "category must be a string up to 60 characters")
    base_cost = inputs.get("base_cost")
    if not _is_int(base_cost) or base_cost < 0:
        return _err(400, "invalid_request", "base_cost must be an integer >= 0")
    max_bid = inputs.get("max_bid")
    if max_bid is not None:
        if not _is_int(max_bid) or max_bid < base_cost:
            return _err(400, "invalid_request", "max_bid must be an integer >= base_cost")
    item_id = str(uuid.uuid4())
    try:
        result = transport["call_db"]("db/items", "create_item", {
            "room_id": room_id,
            "item_id": item_id,
            "title": title,
            "description": description,
            "category": category,
            "base_cost": base_cost,
            "max_bid": max_bid,
            "submitter_participant_id": participant.get("id"),
        })
    except LookupError:
        return _err(404, "not_found", "not found")
    except Exception as e:
        return _err(409, "conflict", str(e) or "conflict")
    mapped = _map_downstream_error(result, default_code=400)
    if mapped:
        return mapped
    item = _unwrap(result, "item", "create_item")
    if item is None:
        item = result
    _audit(transport, room, participant, "item_submitted", {"item_id": item_id, "title": title, "category": category, "base_cost": base_cost, "max_bid": max_bid}, now)
    return {"code": 201, "item": item}


def _remove_item(transport, inputs, participant, room, now):
    room_id = inputs.get("room_id")
    item_id = inputs.get("item_id")
    if not _check_role(participant, ("owner", "moderator")):
        return _err(403, "forbidden", "role not allowed")
    if not item_id or not isinstance(item_id, str):
        return _err(400, "invalid_request", "item_id required")
    phase = room.get("phase") if isinstance(room, dict) else None
    if phase in ("closed", "finalized", "finalization") or (isinstance(room, dict) and room.get("finalized_at")):
        return _err(409, "conflict", "room already finalized")
    try:
        fres = transport["call_db"]("db/finalizations", "get_by_room", {"room_id": room_id, "action": "get_by_room"})
        fin = _unwrap(fres, "finalization", "get_by_room")
        if isinstance(fin, dict) and fin and not _downstream_error(fin):
            return _err(409, "conflict", "room already finalized")
        if isinstance(fin, list) and fin:
            return _err(409, "conflict", "room already finalized")
    except Exception:
        pass
    try:
        ires = transport["call_db"]("db/items", "get_by_id_in_room", {"room_id": room_id, "item_id": item_id})
    except LookupError:
        return _err(404, "not_found", "item not found")
    except Exception:
        return _err(404, "not_found", "item not found")
    mapped = _map_downstream_error(ires, default_code=404)
    if mapped:
        # Only treat explicit not-found style as 404; other errors also surface mapped
        return mapped
    item = _unwrap(ires, "item", "get_by_id_in_room")
    if not item or not isinstance(item, dict) or not item.get("id") and not item.get("item_id"):
        # _unwrap may return direct dict; check emptiness
        if not item:
            return _err(404, "not_found", "item not found")
    if isinstance(item, dict) and item.get("status") == "removed":
        return _err(409, "conflict", "item already removed")
    try:
        result = transport["call_db"]("db/items", "remove_item", {"room_id": room_id, "item_id": item_id})
    except LookupError:
        return _err(404, "not_found", "item not found")
    except RuntimeError as e:
        return _err(409, "conflict", str(e) or "conflict")
    except Exception as e:
        return _err(409, "conflict", str(e) or "conflict")
    mapped2 = _map_downstream_error(result, default_code=409)
    if mapped2:
        return mapped2
    removed = _unwrap(result, "item", "remove_item")
    if removed is None:
        removed = item
    _audit(transport, room, participant, "item_removed", {"item_id": item_id}, now)
    return {"code": 200, "item": removed}


def _place_bid(transport, inputs, participant, room, now, token):
    room_id = inputs.get("room_id")
    item_id = inputs.get("item_id")
    if not _check_role(participant, ("owner", "moderator", "participant")):
        return _err(403, "forbidden", "role not allowed")
    if _rate_limited(token):
        return _err(429, "rate_limited", "rate limit exceeded")
    if not item_id or not isinstance(item_id, str):
        return _err(400, "invalid_request", "item_id required")
    amount = inputs.get("amount")
    if not _is_int(amount) or amount <= 0:
        return _err(400, "invalid_request", "amount must be an integer > 0")
    try:
        result = transport["call_db"]("db/bids", "place_bid_atomic", {
            "room_id": room_id,
            "item_id": item_id,
            "bidder_participant_id": participant.get("id"),
            "amount": amount,
            "now": now,
            "id": str(uuid.uuid4()),
        })
    except LookupError as e:
        return _err(404, "not_found", str(e) or "not found")
    except RuntimeError as e:
        return _err(409, "conflict", str(e) or "conflict")
    except ValueError as e:
        return _err(409, "conflict", str(e) or "conflict")
    except Exception as e:
        low = str(e).lower()
        if "not found" in low or "not_found" in low:
            return _err(404, "not_found", str(e))
        return _err(409, "conflict", str(e) or "conflict")
    mapped = _map_downstream_error(result, default_code=409)
    if mapped:
        return mapped
    payload = _unwrap(result, "place_bid_atomic", "bid_result", "result")
    if not isinstance(payload, dict):
        payload = result if isinstance(result, dict) else {}
    bid = payload.get("bid") if isinstance(payload, dict) else None
    if bid is None and isinstance(result, dict):
        bid = result.get("bid")
    current = payload.get("current_highest_bid") if isinstance(payload, dict) else None
    if current is None and isinstance(result, dict):
        current = result.get("current_highest_bid")
    highest_bidder = payload.get("highest_bidder_participant_id") if isinstance(payload, dict) else None
    if highest_bidder is None and isinstance(result, dict):
        highest_bidder = result.get("highest_bidder_participant_id")
    bid_id = bid.get("id") if isinstance(bid, dict) else None
    _audit(transport, room, participant, "bid_placed", {"item_id": item_id, "amount": amount, "bid_id": bid_id}, now)
    return {"code": 201, "bid": bid, "current_highest_bid": current, "highest_bidder_participant_id": highest_bidder}


def _cast_vote(transport, inputs, participant, room, now, token):
    room_id = inputs.get("room_id")
    item_id = inputs.get("item_id")
    if not _check_role(participant, ("owner", "moderator", "participant")):
        return _err(403, "forbidden", "role not allowed")
    if _rate_limited(token):
        return _err(429, "rate_limited", "rate limit exceeded")
    if not item_id or not isinstance(item_id, str):
        return _err(400, "invalid_request", "item_id required")
    try:
        result = transport["call_db"]("db/votes", "cast_vote", {
            "room_id": room_id,
            "item_id": item_id,
            "voter_participant_id": participant.get("id"),
        })
    except LookupError as e:
        return _err(404, "not_found", str(e) or "not found")
    except RuntimeError as e:
        return _err(409, "conflict", str(e) or "conflict")
    except ValueError as e:
        return _err(409, "conflict", str(e) or "conflict")
    except Exception as e:
        low = str(e).lower()
        if "not found" in low or "not_found" in low:
            return _err(404, "not_found", str(e))
        return _err(409, "conflict", str(e) or "conflict")
    mapped = _map_downstream_error(result, default_code=409)
    if mapped:
        return mapped
    vote = _unwrap(result, "vote", "cast_vote")
    if vote is None:
        vote = result
    vote_id = vote.get("id") if isinstance(vote, dict) else None
    details = {"item_id": item_id}
    if vote_id is not None:
        details["vote_id"] = vote_id
    _audit(transport, room, participant, "vote_cast", details, now)
    return {"code": 201, "vote": vote}
