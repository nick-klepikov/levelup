"""
LevelUp Backend — Flask + SQLite, multi-user
Run: python server.py
"""

from flask import Flask, request, jsonify, send_from_directory, g
from flask_cors import CORS
import sqlite3, json, os, secrets
from datetime import datetime
from functools import wraps

app = Flask(__name__)
CORS(app)

DB       = os.environ.get('DB_PATH', os.path.join(os.path.dirname(__file__), 'levelup.db'))
KEY_FILE = os.path.join(os.path.dirname(__file__), '.levelup_key')

# ── Owner key (your original key) ────────────────────
def load_or_create_owner_key():
    env_key = os.environ.get('LEVELUP_KEY')
    if env_key:
        return env_key
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE) as f:
            return f.read().strip()
    key = secrets.token_urlsafe(32)
    with open(KEY_FILE, 'w') as f:
        f.write(key)
    return key

OWNER_KEY = load_or_create_owner_key()

# ── DB ────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS keys (
            key     TEXT PRIMARY KEY,
            name    TEXT NOT NULL,
            created TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sessions (
            id       INTEGER,
            user_key TEXT NOT NULL,
            win      TEXT,
            score    INTEGER,
            xp       INTEGER,
            duration INTEGER,
            ts       TEXT,
            PRIMARY KEY (id, user_key)
        );
        CREATE TABLE IF NOT EXISTS state (
            user_key TEXT NOT NULL,
            slot     TEXT NOT NULL DEFAULT 'state',
            value    TEXT,
            PRIMARY KEY (user_key, slot)
        );
        """)

        # ── Migrate old single-user data to owner key ──
        # Old sessions table had no user_key column
        cols = [r[1] for r in db.execute("PRAGMA table_info(sessions)").fetchall()]
        if 'user_key' not in cols:
            db.executescript(f"""
                ALTER TABLE sessions ADD COLUMN user_key TEXT NOT NULL DEFAULT '{OWNER_KEY}';
            """)

        # Old state table used key='state' with no user_key column
        state_cols = [r[1] for r in db.execute("PRAGMA table_info(state)").fetchall()]
        if 'user_key' not in state_cols:
            # Rename old table, create new one, migrate data
            db.executescript(f"""
                ALTER TABLE state RENAME TO state_old;
                CREATE TABLE state (
                    user_key TEXT NOT NULL,
                    slot     TEXT NOT NULL DEFAULT 'state',
                    value    TEXT,
                    PRIMARY KEY (user_key, slot)
                );
                INSERT INTO state (user_key, slot, value)
                    SELECT '{OWNER_KEY}', key, value FROM state_old;
                DROP TABLE state_old;
            """)

        # Ensure owner key is registered
        db.execute(
            "INSERT OR IGNORE INTO keys (key, name) VALUES (?, 'owner')",
            (OWNER_KEY,)
        )

    print(f"DB ready at {DB}")

init_db()

# ── Auth ──────────────────────────────────────────────
def require_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if not auth.startswith('Bearer '):
            return jsonify({'error': 'Unauthorized'}), 401
        key = auth[7:]
        with get_db() as db:
            row = db.execute("SELECT key, name FROM keys WHERE key=?", (key,)).fetchone()
        if not row:
            return jsonify({'error': 'Unauthorized'}), 401
        g.user_key  = row['key']
        g.user_name = row['name']
        return f(*args, **kwargs)
    return decorated

def require_owner(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Authorization', '')
        if auth != f'Bearer {OWNER_KEY}':
            return jsonify({'error': 'Forbidden'}), 403
        return f(*args, **kwargs)
    return decorated

# ── Frontend ──────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory(os.path.dirname(__file__), 'index.html')

# ── Health ────────────────────────────────────────────
@app.route('/ping')
def ping():
    return jsonify({'ok': True, 'ts': datetime.utcnow().isoformat()})

# ── Login ─────────────────────────────────────────────
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    key  = data.get('key', '')
    with get_db() as db:
        row = db.execute("SELECT name FROM keys WHERE key=?", (key,)).fetchone()
    if row:
        return jsonify({'ok': True, 'name': row['name']})
    return jsonify({'error': 'Invalid key'}), 401

# ── Admin: manage keys ───────────────────────────────
@app.route('/admin/keys', methods=['GET'])
@require_owner
def list_keys():
    with get_db() as db:
        rows = db.execute("SELECT key, name, created FROM keys ORDER BY created").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/admin/keys', methods=['POST'])
@require_owner
def create_key():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'name required'}), 400
    key = secrets.token_urlsafe(32)
    with get_db() as db:
        db.execute("INSERT INTO keys (key, name) VALUES (?, ?)", (key, name))
    return jsonify({'key': key, 'name': name}), 201

@app.route('/admin/keys/<target_key>', methods=['DELETE'])
@require_owner
def delete_key(target_key):
    if target_key == OWNER_KEY:
        return jsonify({'error': 'Cannot delete owner key'}), 400
    with get_db() as db:
        db.execute("DELETE FROM keys WHERE key=?", (target_key,))
    return jsonify({'ok': True})

# ── Sessions ──────────────────────────────────────────
@app.route('/sessions', methods=['POST'])
@require_key
def add_session():
    data = request.get_json()
    with get_db() as db:
        db.execute(
            "INSERT OR REPLACE INTO sessions (id, user_key, win, score, xp, duration, ts) VALUES (?,?,?,?,?,?,?)",
            (data.get('id'), g.user_key, data.get('win'), data.get('score'),
             data.get('xp'), data.get('duration'), data.get('ts'))
        )
    return jsonify({'ok': True})

@app.route('/sessions', methods=['GET'])
@require_key
def get_sessions():
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM sessions WHERE user_key=? ORDER BY ts DESC", (g.user_key,)
        ).fetchall()
    return jsonify([{k: r[k] for k in r.keys() if k != 'user_key'} for r in rows])

# ── Full state sync ───────────────────────────────────
@app.route('/sync', methods=['GET'])
@require_key
def sync_get():
    with get_db() as db:
        row = db.execute(
            "SELECT value FROM state WHERE user_key=? AND slot='state'", (g.user_key,)
        ).fetchone()
    if row:
        return jsonify(json.loads(row['value']))
    return jsonify({})

@app.route('/sync', methods=['POST'])
@require_key
def sync_post():
    data = request.get_json()
    with get_db() as db:
        db.execute(
            "INSERT OR REPLACE INTO state (user_key, slot, value) VALUES (?, 'state', ?)",
            (g.user_key, json.dumps(data))
        )
        for s in data.get('sessions', []):
            db.execute(
                "INSERT OR REPLACE INTO sessions (id, user_key, win, score, xp, duration, ts) VALUES (?,?,?,?,?,?,?)",
                (s.get('id'), g.user_key, s.get('win'), s.get('score'),
                 s.get('xp'), s.get('duration'), s.get('ts'))
            )
    return jsonify({'ok': True})

# ── Stats ─────────────────────────────────────────────
@app.route('/stats')
@require_key
def stats():
    with get_db() as db:
        total    = db.execute("SELECT COUNT(*) as n FROM sessions WHERE user_key=?", (g.user_key,)).fetchone()['n']
        avg      = db.execute("SELECT AVG(score) as a FROM sessions WHERE user_key=?", (g.user_key,)).fetchone()['a']
        total_xp = db.execute("SELECT SUM(xp) as x FROM sessions WHERE user_key=?", (g.user_key,)).fetchone()['x']
    return jsonify({
        'total_sessions': total,
        'avg_focus': round(avg or 0, 1),
        'total_xp': total_xp or 0
    })

if __name__ == '__main__':
    print(f"\n{'='*54}")
    print(f"  LevelUp backend (multi-user)")
    print(f"  Owner key: {OWNER_KEY}")
    print(f"{'='*54}\n")
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
