# Mini Request Tracker

A small full-stack demo web app for tracking client requests/bookings. Built with Flask + SQLite, with CRUD operations, status updates, search/filter, and a clean dashboard UI.

![Mini Request Tracker](screenshots/dashboard.png)

## What it demonstrates
- Full-stack web app basics (Flask routes + SQLite persistence)
- CRUD: create, list, update status, delete requests
- Search/filter and simple dashboard stats
- Local run with minimal dependencies

## Local run
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5001`.

## Notes
- SQLite database is auto-created locally (`instance/app.db`).
- Demo/portfolio project only; no real client data.
