import os
import sqlite3
import uuid


def _db_path(transport=None):
    if isinstance(transport, dict):
        for key in ("db_path", "database_path", "sqlite_path", "db_file"):
            val = transport.get(key)
            if isinstance(val, str) and val:
                return val
    for key in ("DB_PATH", "DATABASE_PATH", "SQLITE_PATH", "SQLITE_DB_PATH", "DB_FILE"):
        val = os.environ.get(key)
        if val:
            return val
    for key in ("DATABASE_URL", "DB_URL"):
        val = os.environ.get(key)
        if val:
            if val.startswith("sqlite:///"):
                return val[len("sqlite:///"):]
            if val.startswith("sqlite://"):
                return val[len("sqlite://"):]
            if val.startswith("sqlite:"):
                return val[len("sqlite:"):]
            return val
    return "app.db"


def _ensure_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS bids (id TEXT PRIMARY KEY, room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE, item_id TEXT NOT NULL REFERENCES items(id) ON DELETE CASCADE, bidder_participant_id TEXT NOT NULL REFERENCES participants(id), amount INTEGER NOT NULL CHECK(amount>0), created_at TEXT NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_bids_room_item_amount ON bids(room_id,item_id,amount DESC,created_at ASC)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_bids_item_created ON bids(item_id,created_at,id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_bids_bidder_room ON bids(bidder_participant_id,room_id)")


def _connect(transport=None):
    path = _db_path(transport)
    conn = sqlite3.connect(path, timeout=30, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    try:
        conn.execute("PRAGMA busy_timeout=5000")
    except Exception:
        pass
    _ensure_schema(conn)
    return conn


try:
    _init_conn = _connect(None)
    _init_conn.close()
except Exception:
    pass


def _row_to_bid(row):
    if row is None:
        return None
    return {
        "id": row["id"],
        "room_id": row["room_id"],
        "item_id": row["item_id"],
        "bidder_participant_id": row["bidder_participant_id"],
        "amount": int(row["amount"]),
        "created_at": row["created_at"],
    }


def _err(message, code):
    return {"error": message, "code": int(code)}


def _place_bid_atomic(inputs, transport):
    conn = None
    in_txn = False
    try:
        conn = _connect(transport)
        conn.execute("BEGIN IMMEDIATE")
        in_txn = True
        room_id = inputs.get("room_id")
        item_id = inputs.get("item_id")
        bidder_participant_id = inputs.get("bidder_participant_id")
        amount = inputs.get("amount")
        now = inputs.get("now")
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("invalid_amount", 400)
        if not isinstance(room_id, str) or not room_id or not isinstance(item_id, str) or not item_id or not isinstance(bidder_participant_id, str) or not bidder_participant_id or not isinstance(now, str) or not now:
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("invalid_input", 400)
        room_row = conn.execute("SELECT id,phase,expires_at,min_increment,point_budget FROM rooms WHERE id=?", (room_id,)).fetchone()
        if room_row is None:
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("room_not_found", 404)
        phase = room_row["phase"]
        expires_at = room_row["expires_at"]
        min_increment = room_row["min_increment"]
        point_budget = room_row["point_budget"]
        if expires_at is not None and now >= expires_at and phase != "closed":
            conn.execute("UPDATE rooms SET phase='closed' WHERE id=?", (room_id,))
            conn.execute("COMMIT")
            in_txn = False
            return _err("expired", 409)
        if phase != "bidding":
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("phase_not_bidding", 409)
        item_row = conn.execute("SELECT id,room_id,status,base_cost,max_bid FROM items WHERE id=? AND room_id=?", (item_id, room_id)).fetchone()
        if item_row is None:
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("item_not_found", 404)
        if item_row["status"] != "active":
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("item_not_active", 409)
        bidder_row = conn.execute("SELECT id FROM participants WHERE id=?", (bidder_participant_id,)).fetchone()
        if bidder_row is None:
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("bidder_not_found", 404)
        highest_row = conn.execute("SELECT * FROM bids WHERE item_id=? ORDER BY amount DESC,created_at ASC,id ASC LIMIT 1", (item_id,)).fetchone()
        base_cost = item_row["base_cost"]
        max_bid = item_row["max_bid"]
        if highest_row is None:
            if base_cost is not None and amount < base_cost:
                conn.execute("ROLLBACK")
                in_txn = False
                return _err("bid_too_low", 409)
        else:
            inc = min_increment if isinstance(min_increment, int) and not isinstance(min_increment, bool) else 0
            if amount < int(highest_row["amount"]) + inc:
                conn.execute("ROLLBACK")
                in_txn = False
                return _err("bid_too_low", 409)
        if max_bid is not None and amount > max_bid:
            conn.execute("ROLLBACK")
            in_txn = False
            return _err("exceeds_max_bid", 409)
        if point_budget is not None:
            other_rows = conn.execute("SELECT b.item_id AS item_id, b.amount AS amount FROM bids b WHERE b.room_id=? AND b.item_id != ? AND b.bidder_participant_id=? AND b.id=(SELECT b2.id FROM bids b2 WHERE b2.item_id=b.item_id ORDER BY b2.amount DESC,b2.created_at ASC,b2.id ASC LIMIT 1)", (room_id, item_id, bidder_participant_id)).fetchall()
            sum_other = 0
            for r in other_rows:
                sum_other += int(r["amount"])
            prior = 0
            if highest_row is not None and highest_row["bidder_participant_id"] == bidder_participant_id:
                prior = int(highest_row["amount"])
            total = sum_other + amount - prior
            if total > point_budget:
                conn.execute("ROLLBACK")
                in_txn = False
                return _err("budget_exceeded", 409)
        bid_id = inputs.get("id")
        if not isinstance(bid_id, str) or not bid_id:
            bid_id = uuid.uuid4().hex
        conn.execute("INSERT INTO bids (id,room_id,item_id,bidder_participant_id,amount,created_at) VALUES (?,?,?,?,?,?)", (bid_id, room_id, item_id, bidder_participant_id, int(amount), now))
        inserted_row = conn.execute("SELECT * FROM bids WHERE id=?", (bid_id,)).fetchone()
        bid = _row_to_bid(inserted_row)
        conn.execute("COMMIT")
        in_txn = False
        return {"bid": bid, "current_highest_bid": int(amount), "highest_bidder_participant_id": bidder_participant_id}
    except Exception as exc:
        if conn is not None and in_txn:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
        return _err(str(exc) if str(exc) else "internal_error", 500)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _list_by_room(inputs, transport):
    room_id = inputs.get("room_id")
    if not isinstance(room_id, str) or not room_id:
        return _err("invalid_input", 400)
    conn = None
    try:
        conn = _connect(transport)
        rows = conn.execute("SELECT * FROM bids WHERE room_id=? ORDER BY created_at ASC,id ASC", (room_id,)).fetchall()
        return {"bids": [_row_to_bid(r) for r in rows]}
    except Exception as exc:
        return _err(str(exc) if str(exc) else "internal_error", 500)
    finally:
        if conn is not None:
            conn.close()


def _list_by_item(inputs, transport):
    item_id = inputs.get("item_id")
    if not isinstance(item_id, str) or not item_id:
        return _err("invalid_input", 400)
    conn = None
    try:
        conn = _connect(transport)
        rows = conn.execute("SELECT * FROM bids WHERE item_id=? ORDER BY created_at ASC,id ASC", (item_id,)).fetchall()
        return {"bids": [_row_to_bid(r) for r in rows]}
    except Exception as exc:
        return _err(str(exc) if str(exc) else "internal_error", 500)
    finally:
        if conn is not None:
            conn.close()


def _get_highest_by_item(inputs, transport):
    item_id = inputs.get("item_id")
    if not isinstance(item_id, str) or not item_id:
        return _err("invalid_input", 400)
    conn = None
    try:
        conn = _connect(transport)
        row = conn.execute("SELECT * FROM bids WHERE item_id=? ORDER BY amount DESC,created_at ASC,id ASC LIMIT 1", (item_id,)).fetchone()
        return {"bid": _row_to_bid(row) if row is not None else None}
    except Exception as exc:
        return _err(str(exc) if str(exc) else "internal_error", 500)
    finally:
        if conn is not None:
            conn.close()


def _get_highest_per_item(inputs, transport):
    room_id = inputs.get("room_id")
    if not isinstance(room_id, str) or not room_id:
        return _err("invalid_input", 400)
    conn = None
    try:
        conn = _connect(transport)
        rows = conn.execute("SELECT * FROM bids WHERE room_id=? ORDER BY amount DESC,created_at ASC,id ASC", (room_id,)).fetchall()
        highest = {}
        for r in rows:
            bid = _row_to_bid(r)
            iid = bid["item_id"]
            if iid not in highest:
                highest[iid] = {"amount": int(bid["amount"]), "bidder_participant_id": bid["bidder_participant_id"], "bid_id": bid["id"], "created_at": bid["created_at"]}
        return {"highest_per_item": highest}
    except Exception as exc:
        return _err(str(exc) if str(exc) else "internal_error", 500)
    finally:
        if conn is not None:
            conn.close()


def _sum_winning_by_participant(inputs, transport):
    room_id = inputs.get("room_id")
    if not isinstance(room_id, str) or not room_id:
        return _err("invalid_input", 400)
    conn = None
    try:
        conn = _connect(transport)
        rows = conn.execute("SELECT * FROM bids WHERE room_id=? ORDER BY amount DESC,created_at ASC,id ASC", (room_id,)).fetchall()
        seen = set()
        sums = {}
        for r in rows:
            bid = _row_to_bid(r)
            iid = bid["item_id"]
            if iid in seen:
                continue
            seen.add(iid)
            pid = bid["bidder_participant_id"]
            sums[pid] = sums.get(pid, 0) + int(bid["amount"])
        return {"sums": sums}
    except Exception as exc:
        return _err(str(exc) if str(exc) else "internal_error", 500)
    finally:
        if conn is not None:
            conn.close()


ROUTES = {
    "place_bid_atomic": _place_bid_atomic,
    "list_by_room": _list_by_room,
    "list_by_item": _list_by_item,
    "get_highest_by_item": _get_highest_by_item,
    "get_highest_per_item": _get_highest_per_item,
    "sum_winning_by_participant": _sum_winning_by_participant,
}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get("action") or inputs.get("action")
    handler = ROUTES.get(action)
    if handler is None:
        return _err("unknown_action", 400)
    return handler(inputs, transport)
