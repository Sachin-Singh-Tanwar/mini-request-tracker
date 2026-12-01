# Mini Request Tracker

A small full-stack Flask + SQLite web app for managing client/project requests. It includes CRUD, workflow status transitions, activity log, notes, search/filter, dashboard stats, and CSV export.

![Mini Request Tracker](screenshots/dashboard.png)

## Features
- **CRUD:** create, view, update, delete requests
- **Workflow statuses:** New → In Review → In Progress → Done / Closed
- **Activity log:** status changes and note additions are recorded
- **Notes/comments:** add internal notes per request
- **Search & filter:** by text and status
- **CSV export:** export filtered or all requests
- **Local persistence:** SQLite auto-created at `instance/app.db`

## Local run
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5001`.

## Notes
- Demo/portfolio project; no real client data.
- Keyless and local; no external services required.
