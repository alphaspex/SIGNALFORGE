import json
import os
import sqlite3

ROUTES = []
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
RULES = []


def _db_path(transport):
    if isinstance(transport, dict):
        for k in ('db_path', 'database_path', 'sqlite_path', 'db_file'):
            v = transport.get(k)
            if v:
                return str(v)
    for k in ('TITANKRON_DB_PATH', 'DATABASE_PATH', 'DB_PATH', 'SQLITE_PATH', 'DB_FILE', 'DATABASE_FILE', 'SQLITE_DB_PATH'):
        v = os.environ.get(k)
        if v:
            return v
    url = os.environ.get('DATABASE_URL') or os.environ.get('DB_URL') or ''
    if url:
        if url.startswith('sqlite:///'):
            return url[len('sqlite:///'):]
        if url.startswith('sqlite://'):
            return url[len('sqlite://'):]
        if url.startswith('sqlite:'):
            return url[len('sqlite:'):]
        return url
    # Fallback: scan for an existing sqlite file containing rooms table
    try:
        candidates = []
        for root, dirs, files in os.walk('.'):
            # prune deep / hidden
            if root.count(os.sep) > 4:
                dirs[:] = []
                continue
            for f in files:
                if f.endswith(('.db', '.sqlite', '.sqlite3')):
                    candidates.append(os.path.join(root, f))
        for cand in candidates:
            try:
                conn = sqlite3.connect(cand)
                try:
                    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='rooms'")
                    if cur.fetchone():
                        return cand
                finally:
                    conn.close()
            except Exception:
                continue
        if candidates:
            return candidates[0]
    except Exception:
        pass
    return os.environ.get('DB_PATH', 'app.db')


def _connect(transport):
    path = _db_path(transport)
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute('PRAGMA foreign_keys = ON')
    except Exception:
        pass
    return conn


def _init_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS finalizations (room_id TEXT PRIMARY KEY REFERENCES rooms(id) ON DELETE CASCADE, result_json TEXT NOT NULL, created_at TEXT NOT NULL)")


def _require_str(inputs, key):
    v = inputs.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"{key} is required and must be a non-empty string")
    return v


def _parse_result(result_json):
    return json.loads(result_json)


def _get_by_room(conn, room_id):
    cur = conn.execute('SELECT room_id, result_json, created_at FROM finalizations WHERE room_id = ?', (room_id,))
    row = cur.fetchone()
    if row is None:
        return None
    return {'room_id': row['room_id'], 'result': _parse_result(row['result_json']), 'created_at': row['created_at']}


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get('action') or (transport.get('action') if isinstance(transport, dict) else None)
    if action not in ('get_by_room', 'create_if_absent', 'compute_and_store'):
        raise ValueError(f"Unknown action: {action!r}")
    # Validate before txn
    room_id = _require_str(inputs, 'room_id')
    result_in = None
    created_at_in = None
    now_in = None
    if action == 'create_if_absent':
        if 'result' not in inputs or not isinstance(inputs.get('result'), dict):
            raise ValueError('result is required and must be an object')
        result_in = inputs['result']
        created_at_in = _require_str(inputs, 'created_at')
    elif action == 'compute_and_store':
        now_in = _require_str(inputs, 'now')
    conn = _connect(transport)
    try:
        _init_schema(conn)
        if action == 'get_by_room':
            return _get_by_room(conn, room_id)
        if action == 'create_if_absent':
            conn.execute('BEGIN IMMEDIATE')
            try:
                existing = _get_by_room(conn, room_id)
                if existing is not None:
                    conn.execute('COMMIT')
                    return {'created': False, 'finalization': existing}
                result_json = json.dumps(result_in, sort_keys=True)
                conn.execute('INSERT INTO finalizations (room_id, result_json, created_at) VALUES (?, ?, ?)', (room_id, result_json, created_at_in))
                conn.execute('COMMIT')
                return {'created': True, 'finalization': {'room_id': room_id, 'result': result_in, 'created_at': created_at_in}}
            except Exception:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
                raise
        # compute_and_store
        conn.execute('BEGIN IMMEDIATE')
        try:
            existing = _get_by_room(conn, room_id)
            if existing is not None:
                conn.execute('COMMIT')
                return {'created': False, 'finalization': existing}
            # Load room
            cur = conn.execute('SELECT id, phase, point_budget, min_increment FROM rooms WHERE id = ?', (room_id,))
            room = cur.fetchone()
            if room is None:
                raise ValueError(f"room not found: {room_id}")
            room_phase = room['phase']
            room_point_budget = room['point_budget']
            room_min_increment = room['min_increment']
            # Load items
            item_rows = conn.execute('SELECT id, title, base_cost, max_bid, category, status, created_at FROM items WHERE room_id = ? ORDER BY created_at ASC, id ASC', (room_id,)).fetchall()
            # Load bids
            bid_rows = conn.execute('SELECT id, item_id, bidder_participant_id, amount, created_at FROM bids WHERE room_id = ?', (room_id,)).fetchall()
            # Load votes (confirmed column: weight)
            vote_rows = conn.execute('SELECT item_id, weight FROM votes WHERE room_id = ?', (room_id,)).fetchall()
            # Load participants (confirmed columns: id, display_name, role, created_at; no point_budget column)
            part_rows = conn.execute('SELECT id, display_name, role, created_at FROM participants WHERE room_id = ? ORDER BY created_at ASC, id ASC', (room_id,)).fetchall()
            participants_by_id = {}
            for p in part_rows:
                participants_by_id[p['id']] = p
            # Group bids by item
            bids_by_item = {}
            for b in bid_rows:
                bids_by_item.setdefault(b['item_id'], []).append(b)
            # Votes per item
            votes_count = {}
            vote_score_map = {}
            for v in vote_rows:
                iid = v['item_id']
                votes_count[iid] = votes_count.get(iid, 0) + 1
                w = v['weight']
                try:
                    wi = int(w) if w is not None else 1
                except Exception:
                    wi = 1
                vote_score_map[iid] = vote_score_map.get(iid, 0) + wi
            winners = []
            rejected_items = []
            # items already ordered by created_at ASC, id ASC for rejected determinism
            for it in item_rows:
                item_id = it['id']
                title = it['title']
                base_cost = it['base_cost']
                max_bid = it['max_bid']
                category = it['category']
                status = it['status']
                created_at = it['created_at']
                item_bids = bids_by_item.get(item_id, [])
                highest = None
                if item_bids:
                    # max amount, tie created_at ASC then id ASC
                    sorted_bids = sorted(item_bids, key=lambda b: (-(b['amount'] if b['amount'] is not None else 0), b['created_at'] or '', b['id'] or ''))
                    highest = sorted_bids[0]
                is_winner = False
                if status == 'active' and highest is not None:
                    hb = highest['amount']
                    if hb is not None and base_cost is not None and hb >= base_cost and (max_bid is None or hb <= max_bid):
                        is_winner = True
                if is_winner:
                    hb = int(highest['amount'])
                    bidder_id = highest['bidder_participant_id']
                    part = participants_by_id.get(bidder_id)
                    display_name = part['display_name'] if part is not None else None
                    winners.append({
                        'item_id': item_id,
                        'title': title,
                        'winning_bid': hb,
                        'highest_bidder_participant_id': bidder_id,
                        'highest_bidder_display_name': display_name,
                        'votes': int(votes_count.get(item_id, 0)),
                        'vote_score': int(vote_score_map.get(item_id, 0)),
                        'created_at': created_at,
                        'base_cost': base_cost,
                        'max_bid': max_bid,
                        'category': category,
                    })
                else:
                    if status != 'active':
                        reason = 'removed'
                    elif not item_bids:
                        reason = 'no_bid'
                    elif highest['amount'] is not None and base_cost is not None and highest['amount'] < base_cost:
                        reason = 'below_base'
                    elif max_bid is not None and highest is not None and highest['amount'] is not None and highest['amount'] > max_bid:
                        reason = 'above_max'
                    else:
                        # Fallback deterministic (should not happen for non-winners)
                        reason = 'no_bid'
                    rejected_items.append({'item_id': item_id, 'title': title, 'reason': reason})
            winners_sorted = sorted(winners, key=lambda w: (-w['winning_bid'], -w['vote_score'], w['created_at'] or '', w['item_id'] or ''))
            total = sum(w['winning_bid'] for w in winners_sorted)
            spent_by_participant = {}
            for w in winners_sorted:
                pid = w['highest_bidder_participant_id']
                spent_by_participant[pid] = spent_by_participant.get(pid, 0) + w['winning_bid']
            remaining_budgets = []
            for p in part_rows:
                pid = p['id']
                # participant point_budget column does not exist in confirmed schema; use room point_budget
                pb = room_point_budget
                spent = int(spent_by_participant.get(pid, 0))
                remaining = (pb - spent) if pb is not None else -spent
                remaining_budgets.append({
                    'participant_id': pid,
                    'display_name': p['display_name'],
                    'role': p['role'],
                    'point_budget': pb,
                    'spent_winning': spent,
                    'remaining': remaining,
                })
            result_obj = {
                'room_id': room_id,
                'finalized_at': now_in,
                'phase': room_phase,
                'point_budget': room_point_budget,
                'min_increment': room_min_increment,
                'winners': winners_sorted,
                'totals': {'total_winning_bid': total, 'sum': total},
                'remaining_budgets': remaining_budgets,
                'rejected_items': rejected_items,
                'tie_breaker': 'highest_bid DESC, vote_score DESC, created_at ASC, item_id ASC',
            }
            result_json = json.dumps(result_obj, sort_keys=True)
            conn.execute('INSERT INTO finalizations (room_id, result_json, created_at) VALUES (?, ?, ?)', (room_id, result_json, now_in))
            conn.execute('COMMIT')
            return {'created': True, 'finalization': {'room_id': room_id, 'result': result_obj, 'created_at': now_in}}
        except Exception:
            try:
                conn.execute('ROLLBACK')
            except Exception:
                pass
            raise
    finally:
        conn.close()
