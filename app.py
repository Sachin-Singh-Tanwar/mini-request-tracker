import sqlite3
from pathlib import Path
from flask import Flask, jsonify, render_template, request, g

BASE = Path(__file__).parent
DB_PATH = BASE / 'instance' / 'app.db'
DB_PATH.parent.mkdir(exist_ok=True)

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
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    db.commit(); db.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/requests', methods=['GET'])
def list_requests():
    q = (request.args.get('q') or '').lower().strip()
    status = request.args.get('status') or ''
    db = get_db()
    rows = db.execute('SELECT * FROM requests ORDER BY created_at DESC, id DESC').fetchall()
    items = [dict(r) for r in rows]
    if q:
        items = [r for r in items if q in r['name'].lower() or q in r['email'].lower() or q in (r['notes'] or '').lower() or q in r['service'].lower()]
    if status:
        items = [r for r in items if r['status'] == status]
    stats = {
        'total': len(rows),
        'new': sum(1 for r in rows if r['status']=='New'),
        'in_progress': sum(1 for r in rows if r['status']=='In Progress'),
        'done': sum(1 for r in rows if r['status']=='Done'),
    }
    return jsonify({'items': items, 'stats': stats})

@app.route('/api/requests', methods=['POST'])
def create_request():
    data = request.get_json(force=True)
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip()
    service = (data.get('service') or '').strip()
    budget = (data.get('budget') or '').strip()
    notes = (data.get('notes') or '').strip()
    if not name or not email or not service:
        return jsonify({'error': 'name, email, service are required'}), 400
    db = get_db()
    db.execute('INSERT INTO requests (name,email,service,budget,status,notes) VALUES (?,?,?,?,?,?)',
               (name,email,service,budget,'New',notes))
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/requests/<int:req_id>', methods=['PATCH'])
def update_request(req_id):
    data = request.get_json(force=True)
    status = data.get('status')
    if status not in ['New','In Progress','Done','Closed']:
        return jsonify({'error':'invalid status'}), 400
    db = get_db()
    db.execute('UPDATE requests SET status=? WHERE id=?', (status, req_id))
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/requests/<int:req_id>', methods=['DELETE'])
def delete_request(req_id):
    db = get_db()
    db.execute('DELETE FROM requests WHERE id=?', (req_id,))
    db.commit()
    return jsonify({'ok': True})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5001)
