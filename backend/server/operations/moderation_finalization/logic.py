import json
from datetime import datetime, timezone

OUTBOUND_BRIDGES = {
    'db/rooms': ['get_room', 'lazy_expire', 'set_voting_locked', 'update_phase'],
    'db/participants': ['get_by_session', 'get_by_id_in_room', 'list_by_room', 'promote_to_moderator'],
    'db/items': ['list_by_room', 'get_by_id_in_room'],
    'db/bids': ['list_by_room', 'get_highest_per_item'],
    'db/votes': ['list_by_room', 'counts_by_room'],
    'db/audit_events': ['append_event', 'list_by_room'],
    'db/finalizations': ['compute_and_store', 'get_by_room'],
}

ALLOWED_CALLERS = []

RULES = {
    'lock_voting': {'auth': 'session_token required via header X-Session-Token (case-insensitive, precedence) or body session_token, cross-room denied 401', 'roles': ['owner', 'moderator'], 'lazy_expire': 'blocks mutation if expired (409)', 'phase': 'voting only'},
    'promote_participant': {'auth': 'session_token required via header X-Session-Token (case-insensitive, precedence) or body session_token, cross-room denied 401', 'roles': ['owner'], 'lazy_expire': 'blocks mutation if expired (409)', 'target_role': 'participant only'},
    'finalize_room': {'auth': 'session_token required via header X-Session-Token (case-insensitive, precedence) or body session_token, cross-room denied 401', 'roles': ['owner', 'moderator'], 'lazy_expire': 'first, idempotent if finalization exists', 'phase': ['voting', 'closed']},
    'list_audit': {'auth': 'session_token required via header X-Session-Token (case-insensitive, precedence) or body session_token, cross-room denied 401', 'roles': ['owner', 'moderator'], 'lazy_expire': 'called but does not block GET after expiry'},
    'export_room': {'auth': 'session_token required via header X-Session-Token (case-insensitive, precedence) or body session_token, cross-room denied 401', 'roles': ['owner', 'moderator'], 'lazy_expire': 'called but does not block export', 'format': ['json', 'text']},
}

ACTION_CONTRACTS = {
    'lock_voting': {'room_id': 'string', 'session_token': 'string?', 'headers': 'dict?'},
    'promote_participant': {'room_id': 'string', 'participant_id': 'string', 'session_token': 'string?', 'headers': 'dict?'},
    'finalize_room': {'room_id': 'string', 'session_token': 'string?', 'headers': 'dict?'},
    'list_audit': {'room_id': 'string', 'session_token': 'string?', 'headers': 'dict?'},
    'export_room': {'room_id': 'string', 'format': 'string?', 'session_token': 'string?', 'headers': 'dict?'},
}


def _now():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _err(code, error, message):
    return {'code': code, 'error': error, 'message': message}


def _call(transport, service, action, payload):
    return transport['call_db'](service, action, payload)


def _strip(obj):
    if isinstance(obj, dict):
        return {k: v for k, v in obj.items() if k != 'session_token'}
    return obj


def _unwrap_participant(result):
    if result is None:
        return None
    if isinstance(result, dict):
        if isinstance(result.get('participant'), dict):
            return result['participant']
        return result
    return result


def _unwrap_room(result):
    if result is None:
        return None
    if isinstance(result, dict):
        if isinstance(result.get('room'), dict):
            return result['room']
        return result
    return result


def _unwrap_list(result, key=None):
    if result is None:
        return []
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        if key and isinstance(result.get(key), list):
            return result[key]
        for k in ('participants', 'bids', 'items', 'votes', 'events', 'audit_events', 'rows', 'data'):
            if isinstance(result.get(k), list):
                return result[k]
        return []
    return []


def _resolve_token(inputs):
    if not isinstance(inputs, dict):
        return None
    headers = inputs.get('headers')
    if isinstance(headers, dict):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == 'x-session-token' and isinstance(v, str) and v.strip():
                return v.strip()
    for k, v in inputs.items():
        if isinstance(k, str) and k.lower() == 'x-session-token' and isinstance(v, str) and v.strip():
            return v.strip()
    body = inputs.get('session_token')
    if isinstance(body, str) and body.strip():
        return body.strip()
    return None


def _auth(transport, session_token, room_id):
    if not isinstance(session_token, str) or not session_token.strip():
        return None, _err(401, 'unauthorized', 'unauthorized')
    token = session_token.strip()
    result = _call(transport, 'db/participants', 'get_by_session', {'session_token': token})
    participant = _unwrap_participant(result)
    if not participant or not isinstance(participant, dict) or not participant:
        return None, _err(401, 'unauthorized', 'unauthorized')
    if participant.get('room_id') != room_id:
        return None, _err(401, 'unauthorized', 'unauthorized')
    return participant, None


def _get_room(transport, room_id):
    result = _call(transport, 'db/rooms', 'get_room', {'room_id': room_id})
    room = _unwrap_room(result)
    if not room or not isinstance(room, dict) or not room:
        return None
    return room


def _lazy_expire(transport, room_id, now):
    result = _call(transport, 'db/rooms', 'lazy_expire', {'room_id': room_id, 'now': now})
    expired = False
    room = None
    if isinstance(result, dict):
        if result.get('expired') is True:
            expired = True
        room = _unwrap_room(result)
        if room and room.get('phase') == 'expired':
            expired = True
        if result.get('phase') == 'expired':
            expired = True
    # re-fetch authoritative room if possible
    try:
        fresh = _get_room(transport, room_id)
    except Exception:
        fresh = None
    if fresh:
        room = fresh
        if room.get('phase') == 'expired':
            expired = True
    if room is None:
        room = {}
    return room, expired


def _is_owner_moderator(participant):
    return participant.get('role') in ('owner', 'moderator')


def _map_audit_event(row):
    if not isinstance(row, dict):
        row = {}
    details = row.get('details')
    if not isinstance(details, dict):
        raw = row.get('details_json')
        if isinstance(raw, str) and raw:
            try:
                parsed = json.loads(raw)
                details = parsed if isinstance(parsed, dict) else {}
            except Exception:
                details = {}
        elif isinstance(details, dict):
            pass
        else:
            details = {}
    return {
        'id': row.get('id'),
        'room_id': row.get('room_id'),
        'actor_participant_id': row.get('actor_participant_id'),
        'actor_display_name': row.get('actor_display_name'),
        'event_type': row.get('event_type'),
        'details': details,
        'created_at': row.get('created_at'),
    }


def _shape_finalization(fin, room_id, now):
    if not isinstance(fin, dict) or not fin:
        return None
    # unwrap {finalization: {...}}
    if isinstance(fin.get('finalization'), dict):
        fin = fin['finalization']
    return {
        'room_id': fin.get('room_id') or room_id,
        'result': fin.get('result') if isinstance(fin.get('result'), dict) else (fin.get('result') or {}),
        'created_at': fin.get('created_at') or now,
    }


def _get_finalization(transport, room_id):
    result = _call(transport, 'db/finalizations', 'get_by_room', {'room_id': room_id, 'action': 'get_by_room'})
    if result is None:
        return None
    if isinstance(result, dict):
        if isinstance(result.get('finalization'), dict):
            inner = result['finalization']
            if not inner:
                return None
            return inner
        if not result:
            return None
        return result
    return result


def _validate_required(inputs, fields):
    for f in fields:
        if not inputs.get(f):
            return _err(400, 'validation_error', f"missing required field: {f}")
    return None


def _lock_voting(inputs, transport):
    room_id = inputs.get('room_id')
    err = _validate_required(inputs, ['room_id'])
    if err:
        return err
    now = _now()
    actor, err = _auth(transport, _resolve_token(inputs), room_id)
    if err:
        return err
    room = _get_room(transport, room_id)
    if room is None:
        return _err(404, 'not_found', 'room not found')
    room, expired = _lazy_expire(transport, room_id, now)
    if expired:
        return _err(409, 'conflict', 'room expired')
    if not _is_owner_moderator(actor):
        return _err(403, 'forbidden', 'forbidden')
    if room.get('phase') != 'voting':
        return _err(409, 'conflict', 'room phase is not voting')
    if room.get('voting_locked'):
        return _err(409, 'conflict', 'voting already locked')
    result = _call(transport, 'db/rooms', 'set_voting_locked', {'room_id': room_id})
    updated = _unwrap_room(result)
    _call(transport, 'db/audit_events', 'append_event', {
        'room_id': room_id,
        'actor_participant_id': actor.get('id'),
        'actor_display_name': actor.get('display_name'),
        'event_type': 'voting_locked',
        'details': {'room_id': room_id},
        'created_at': now,
    })
    if not updated or not isinstance(updated, dict) or not updated:
        fresh = _get_room(transport, room_id)
        updated = fresh if fresh else room
    return {'code': 200, 'room': _strip(updated)}


def _promote_participant(inputs, transport):
    room_id = inputs.get('room_id')
    participant_id = inputs.get('participant_id')
    err = _validate_required(inputs, ['room_id', 'participant_id'])
    if err:
        return err
    now = _now()
    actor, err = _auth(transport, _resolve_token(inputs), room_id)
    if err:
        return err
    if actor.get('role') != 'owner':
        return _err(403, 'forbidden', 'forbidden')
    room = _get_room(transport, room_id)
    if room is None:
        return _err(404, 'not_found', 'room not found')
    room, expired = _lazy_expire(transport, room_id, now)
    if expired:
        return _err(409, 'conflict', 'room expired')
    target_raw = _call(transport, 'db/participants', 'get_by_id_in_room', {'participant_id': participant_id, 'room_id': room_id})
    target = _unwrap_participant(target_raw)
    if not target or not isinstance(target, dict) or not target:
        return _err(404, 'not_found', 'participant not found')
    if target.get('role') != 'participant':
        return _err(409, 'conflict', 'only participant can be promoted')
    promoted_raw = _call(transport, 'db/participants', 'promote_to_moderator', {'participant_id': participant_id, 'room_id': room_id})
    promoted = _unwrap_participant(promoted_raw)
    if not promoted or not isinstance(promoted, dict):
        promoted = target
    _call(transport, 'db/audit_events', 'append_event', {
        'room_id': room_id,
        'actor_participant_id': actor.get('id'),
        'actor_display_name': actor.get('display_name'),
        'event_type': 'role_changed',
        'details': {'participant_id': participant_id, 'target_participant_id': participant_id, 'from_role': 'participant', 'to_role': 'moderator', 'room_id': room_id},
        'created_at': now,
    })
    return {'code': 200, 'participant': _strip(promoted)}


def _finalize_room(inputs, transport):
    room_id = inputs.get('room_id')
    err = _validate_required(inputs, ['room_id'])
    if err:
        return err
    now = _now()
    actor, err = _auth(transport, _resolve_token(inputs), room_id)
    if err:
        return err
    if not _is_owner_moderator(actor):
        return _err(403, 'forbidden', 'forbidden')
    room = _get_room(transport, room_id)
    if room is None:
        return _err(404, 'not_found', 'room not found')
    room, expired = _lazy_expire(transport, room_id, now)
    existing = _get_finalization(transport, room_id)
    if existing:
        shaped = _shape_finalization(existing, room_id, now)
        if shaped:
            fresh = _get_room(transport, room_id) or room
            return {'code': 200, 'finalization': shaped, 'room': _strip(fresh)}
    if room.get('phase') not in ('voting', 'closed'):
        return _err(409, 'conflict', 'room phase does not allow finalization')
    result = _call(transport, 'db/finalizations', 'compute_and_store', {'room_id': room_id, 'now': now, 'action': 'compute_and_store'})
    created = None
    fin_raw = None
    if isinstance(result, dict):
        if 'finalization' in result:
            fin_raw = result.get('finalization')
            created = result.get('created')
        else:
            fin_raw = result
            created = result.get('created')
    else:
        fin_raw = result
    shaped = _shape_finalization(fin_raw, room_id, now) if fin_raw else {'room_id': room_id, 'result': {}, 'created_at': now}
    if created is True:
        _call(transport, 'db/audit_events', 'append_event', {
            'room_id': room_id,
            'actor_participant_id': actor.get('id'),
            'actor_display_name': actor.get('display_name'),
            'event_type': 'finalized',
            'details': {'room_id': room_id},
            'created_at': now,
        })
    fresh = _get_room(transport, room_id) or room
    return {'code': 200, 'finalization': shaped, 'room': _strip(fresh)}


def _list_audit(inputs, transport):
    room_id = inputs.get('room_id')
    err = _validate_required(inputs, ['room_id'])
    if err:
        return err
    now = _now()
    actor, err = _auth(transport, _resolve_token(inputs), room_id)
    if err:
        return err
    if not _is_owner_moderator(actor):
        return _err(403, 'forbidden', 'forbidden')
    room = _get_room(transport, room_id)
    if room is None:
        return _err(404, 'not_found', 'room not found')
    room, expired = _lazy_expire(transport, room_id, now)
    result = _call(transport, 'db/audit_events', 'list_by_room', {'room_id': room_id})
    rows = _unwrap_list(result, 'events')
    events = [_map_audit_event(r) for r in rows]
    return {'code': 200, 'events': events}


def _export_room(inputs, transport):
    room_id = inputs.get('room_id')
    err = _validate_required(inputs, ['room_id'])
    if err:
        return err
    now = _now()
    actor, err = _auth(transport, _resolve_token(inputs), room_id)
    if err:
        return err
    if not _is_owner_moderator(actor):
        return _err(403, 'forbidden', 'forbidden')
    room = _get_room(transport, room_id)
    if room is None:
        return _err(404, 'not_found', 'room not found')
    fmt = inputs.get('format') or 'json'
    if fmt not in ('json', 'text'):
        return _err(400, 'validation_error', 'invalid format')
    room, expired = _lazy_expire(transport, room_id, now)
    participants_raw = _call(transport, 'db/participants', 'list_by_room', {'room_id': room_id})
    participants = [_strip(p) if isinstance(p, dict) else p for p in _unwrap_list(participants_raw, 'participants')]
    items_raw = _call(transport, 'db/items', 'list_by_room', {'room_id': room_id})
    items = _unwrap_list(items_raw, 'items')
    bids_raw = _call(transport, 'db/bids', 'list_by_room', {'room_id': room_id})
    bids = _unwrap_list(bids_raw, 'bids')
    votes_raw = _call(transport, 'db/votes', 'list_by_room', {'room_id': room_id})
    votes = _unwrap_list(votes_raw, 'votes')
    highest_raw = _call(transport, 'db/bids', 'get_highest_per_item', {'room_id': room_id})
    highest_per_item = {}
    if isinstance(highest_raw, dict):
        if isinstance(highest_raw.get('highest_per_item'), dict):
            highest_per_item = highest_raw['highest_per_item']
        else:
            highest_per_item = highest_raw
    counts_raw = _call(transport, 'db/votes', 'counts_by_room', {'room_id': room_id})
    counts = {}
    if isinstance(counts_raw, dict):
        if isinstance(counts_raw.get('counts_by_room'), dict):
            counts = counts_raw['counts_by_room']
        else:
            counts = counts_raw
    fin_raw = _get_finalization(transport, room_id)
    finalization = _shape_finalization(fin_raw, room_id, now) if fin_raw else None
    audit_raw = _call(transport, 'db/audit_events', 'list_by_room', {'room_id': room_id})
    audit_rows = _unwrap_list(audit_raw, 'events')
    events = [_map_audit_event(r) for r in audit_rows]
    audit_summary = {'events': events, 'count': len(events)}
    enriched = []
    for item in items:
        if not isinstance(item, dict):
            enriched.append(item)
            continue
        copy = _strip(dict(item))
        iid = copy.get('id') or copy.get('item_id')
        entry = highest_per_item.get(iid) if iid is not None else None
        current = 0
        bidder = ''
        bidder_pid = ''
        if isinstance(entry, dict):
            current = entry.get('amount', entry.get('current_highest_bid', entry.get('highest_bid', 0)))
            if current is None:
                current = 0
            bidder_pid = entry.get('bidder_participant_id') or entry.get('highest_bidder_participant_id') or entry.get('participant_id') or ''
            bidder = entry.get('bidder_display_name') or entry.get('highest_bidder') or entry.get('display_name') or bidder_pid or ''
        elif isinstance(entry, (int, float)):
            current = entry
        elif entry is not None:
            current = entry
        copy['current_highest_bid'] = current
        copy['highest_bidder'] = bidder
        copy['highest_bidder_participant_id'] = bidder_pid
        vc = counts.get(iid, 0) if isinstance(counts, dict) else 0
        copy['vote_count'] = vc if vc is not None else 0
        enriched.append(copy)
    clean_room = _strip(room) if isinstance(room, dict) else room
    if fmt == 'json':
        return {'code': 200, 'format': 'json', 'content_type': 'application/json', 'room': clean_room, 'participants': participants, 'items': enriched, 'bids': bids, 'votes': votes, 'finalization': finalization, 'audit_summary': audit_summary, 'exported_at': now}
    # text format
    lines = []
    rid = (clean_room.get('id') if isinstance(clean_room, dict) else None) or room_id
    title = clean_room.get('title', '') if isinstance(clean_room, dict) else ''
    phase = clean_room.get('phase', '') if isinstance(clean_room, dict) else ''
    join_code = clean_room.get('join_code', '') if isinstance(clean_room, dict) else ''
    lines.append(f"Room {rid} {title} phase={phase} join_code={join_code}")
    lines.append('Items:')
    for it in enriched:
        if not isinstance(it, dict):
            continue
        lines.append('|'.join([
            str(it.get('id') or it.get('item_id') or ''),
            str(it.get('title') or ''),
            str(it.get('status') or ''),
            str(it.get('base_cost') if it.get('base_cost') is not None else ''),
            str(it.get('max_bid') if it.get('max_bid') is not None else ''),
            str(it.get('current_highest_bid') if it.get('current_highest_bid') is not None else 0),
            str(it.get('highest_bidder') or ''),
            str(it.get('vote_count') if it.get('vote_count') is not None else 0),
        ]))
    lines.append('Bids:')
    for b in bids:
        if not isinstance(b, dict):
            continue
        lines.append('|'.join([
            str(b.get('id') or b.get('bid_id') or ''),
            str(b.get('item_id') or ''),
            str(b.get('bidder_participant_id') or b.get('participant_id') or ''),
            str(b.get('amount') if b.get('amount') is not None else ''),
            str(b.get('created_at') or ''),
        ]))
    lines.append('Votes:')
    for v in votes:
        if not isinstance(v, dict):
            continue
        lines.append('|'.join([
            str(v.get('id') or v.get('vote_id') or ''),
            str(v.get('item_id') or ''),
            str(v.get('voter_participant_id') or b.get('participant_id') if False else (v.get('voter_participant_id') or v.get('participant_id') or '')),
            str(v.get('created_at') or ''),
        ]))
    if finalization and isinstance(finalization.get('result'), dict) and finalization.get('result'):
        result = finalization['result']
        lines.append('Results:')
        winners = result.get('winners')
        if isinstance(winners, list):
            for w in winners:
                if isinstance(w, dict):
                    lines.append('|'.join(['winner', str(w.get('item_id') or ''), str(w.get('participant_id') or w.get('winner_participant_id') or w.get('bidder_participant_id') or ''), str(w.get('amount') if w.get('amount') is not None else (w.get('bid') if w.get('bid') is not None else (w.get('price') if w.get('price') is not None else '')))]))
                else:
                    lines.append(f"winner|{w}")
        elif isinstance(winners, dict):
            for k, val in winners.items():
                if isinstance(val, dict):
                    lines.append('|'.join(['winner', str(k), str(val.get('participant_id') or val.get('winner_participant_id') or val.get('bidder_participant_id') or ''), str(val.get('amount') if val.get('amount') is not None else '')]))
                else:
                    lines.append('|'.join(['winner', str(k), str(val), '']))
        rejected = result.get('rejected')
        if isinstance(rejected, list):
            for r in rejected:
                if isinstance(r, dict):
                    lines.append('|'.join(['rejected', str(r.get('item_id') or ''), str(r.get('participant_id') or r.get('bidder_participant_id') or ''), str(r.get('amount') if r.get('amount') is not None else (r.get('reason') or ''))]))
                else:
                    lines.append(f"rejected|{r}")
        elif isinstance(rejected, dict):
            for k, val in rejected.items():
                if isinstance(val, dict):
                    lines.append('|'.join(['rejected', str(k), str(val.get('participant_id') or val.get('bidder_participant_id') or ''), str(val.get('amount') if val.get('amount') is not None else (val.get('reason') or ''))]))
                else:
                    lines.append('|'.join(['rejected', str(k), str(val), '']))
        remaining = result.get('remaining_budgets')
        if remaining is None:
            remaining = result.get('remaining_budget')
        if isinstance(remaining, dict):
            for k, val in remaining.items():
                lines.append('|'.join(['remaining_budget', str(k), str(val)]))
        elif isinstance(remaining, list):
            for r in remaining:
                if isinstance(r, dict):
                    lines.append('|'.join(['remaining_budget', str(r.get('participant_id') or r.get('id') or ''), str(r.get('amount') if r.get('amount') is not None else (r.get('remaining_budget') if r.get('remaining_budget') is not None else (r.get('remaining') or '')))]))
                else:
                    lines.append(f"remaining_budget|{r}")
    else:
        lines.append('Results: none')
    body = '\n'.join(lines)
    return {'code': 200, 'format': 'text', 'content_type': 'text/plain', 'body': body, 'text': body, 'room_id': room_id, 'exported_at': now}


ROUTES = {
    'lock_voting': _lock_voting,
    'promote_participant': _promote_participant,
    'finalize_room': _finalize_room,
    'list_audit': _list_audit,
    'export_room': _export_room,
}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    handler = ROUTES.get(action)
    if handler is None:
        return _err(400, 'invalid_action', f"unknown action: {action}")
    return handler(inputs, transport)
