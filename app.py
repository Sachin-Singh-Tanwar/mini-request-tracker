import csv, io, sqlite3
from pathlib import Path
from flask import Flask, g, jsonify, render_template, request, Response

BASE = Path(__file__).parent
DB_PATH = BASE / 'instance' / 'app.db'
DB_PATH.parent.mkdir(exist_ok=True)
STATUSES = ['New', 'In Review', 'In Progress', 'Done', 'Closed']

app = Flask(__name__)

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_):
    db = g.pop('db', None)
    if db: db.close()

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute('''CREATE TABLE IF NOT EXISTS requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        service TEXT NOT NULL,
        budget TEXT,
        status TEXT NOT NULL DEFAULT 'New',
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    db.execute('''CREATE TABLE IF NOT EXISTS activity (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        request_id INTEGER NOT NULL,
        action TEXT NOT NULL,
        detail TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(request_id) REFERENCES requests(id) ON DELETE CASCADE
    )''')
    db.commit(); db.close()

def log_activity(db, request_id, action, detail=''):
    db.execute('INSERT INTO activity (request_id, action, detail) VALUES (?,?,?)', (request_id, action, detail))

def row_to_dict(r):
    d = dict(r)
    return d

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/requests')
def list_requests():
    q = (request.args.get('q') or '').lower().strip()
    status = request.args.get('status') or ''
    db = get_db()
    rows = db.execute('SELECT * FROM requests ORDER BY updated_at DESC, id DESC').fetchall()
    items = [row_to_dict(r) for r in rows]
    if q:
        items = [r for r in items if q in ' '.join([r['name'], r['email'], r['service'], r.get('budget') or '', r.get('notes') or '']).lower()]
    if status:
        items = [r for r in items if r['status'] == status]
    all_rows = [row_to_dict(r) for r in rows]
    stats = {
        'total': len(all_rows),
        'new': sum(1 for r in all_rows if r['status']=='New'),
        'active': sum(1 for r in all_rows if r['status'] in ['In Review','In Progress']),
        'done': sum(1 for r in all_rows if r['status'] in ['Done','Closed']),
    }
    return jsonify({'items': items, 'stats': stats, 'statuses': STATUSES})

@app.route('/api/requests/<int:req_id>')
def get_request(req_id):
    db = get_db()
    r = db.execute('SELECT * FROM requests WHERE id=?', (req_id,)).fetchone()
    if not r: return jsonify({'error':'not found'}), 404
    activity = db.execute('SELECT * FROM activity WHERE request_id=? ORDER BY created_at DESC, id DESC', (req_id,)).fetchall()
    return jsonify({'item': row_to_dict(r), 'activity': [row_to_dict(a) for a in activity]})

@app.route('/api/requests', methods=['POST'])
def create_request():
    data = request.get_json(force=True)
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    service = (data.get('service') or '').strip()
    budget = (data.get('budget') or '').strip()
    notes = (data.get('notes') or '').strip()
    if not name or not email or not service:
        return jsonify({'error':'name, email, service are required'}), 400
    if '@' not in email or '.' not in email.split('@')[-1]:
        return jsonify({'error':'invalid email'}), 400
    db = get_db()
    cur = db.execute('INSERT INTO requests (name,email,service,budget,status,notes) VALUES (?,?,?,?,?,?)',
                     (name,email,service,budget,'New',notes))
    req_id = cur.lastrowid
    log_activity(db, req_id, 'created', f'Request created with status New')
    if notes:
        log_activity(db, req_id, 'note', notes)
    db.commit()
    return jsonify({'ok': True, 'id': req_id})

@app.route('/api/requests/<int:req_id>', methods=['PATCH'])
def update_request(req_id):
    data = request.get_json(force=True)
    db = get_db()
    r = db.execute('SELECT * FROM requests WHERE id=?', (req_id,)).fetchone()
    if not r: return jsonify({'error':'not found'}), 404
    status = data.get('status', r['status'])
    note = (data.get('note') or '').strip()
    if status not in STATUSES:
        return jsonify({'error':'invalid status'}), 400
    changes = []
    if status != r['status']:
        db.execute('UPDATE requests SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?', (status, req_id))
        log_activity(db, req_id, 'status_changed', f"{r['status']} -> {status}")
        changes.append('status')
    if note:
        log_activity(db, req_id, 'note', note)
        # also append to notes field for quick view
        existing = (r['notes'] or '').strip()
        new_notes = (existing + "\n" + note).strip() if existing else note
        db.execute('UPDATE requests SET notes=?, updated_at=CURRENT_TIMESTAMP WHERE id=?', (new_notes, req_id))
        changes.append('note')
    if not changes:
        return jsonify({'ok': True, 'message': 'no changes'})
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/requests/<int:req_id>', methods=['DELETE'])
def delete_request(req_id):
    db = get_db()
    db.execute('DELETE FROM activity WHERE request_id=?', (req_id,))
    db.execute('DELETE FROM requests WHERE id=?', (req_id,))
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/export.csv')
def export_csv():
    db = get_db()
    rows = db.execute('SELECT * FROM requests ORDER BY created_at DESC').fetchall()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(['id','name','email','service','budget','status','notes','created_at','updated_at'])
    for r in rows:
        w.writerow([r['id'],r['name'],r['email'],r['service'],r['budget'],r['status'],r['notes'],r['created_at'],r['updated_at']])
    return Response(out.getvalue(), mimetype='text/csv', headers={'Content-Disposition':'attachment; filename=requests.csv'})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5001)
