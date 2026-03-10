# FocusAtom MVP

FocusAtom is a Flask-based productivity app for managing deep work sessions.

## Features
- Email/password registration and login
- Reusable task creation
- Focus session start/stop flow (one active session per user)
- Global "people focusing now" counter
- Dashboard with today's stats
- Focus mode screen with large timer
- Session history grouped by day

## Project structure

```text
focusatom/
  app.py
  models.py
  routes.py
  database.db
  templates/
  static/
```

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies:

```bash
pip install flask flask_sqlalchemy werkzeug
```

3. Start the app:

```bash
cd focusatom
python app.py
```

4. Open your browser at `http://127.0.0.1:5000`.

The SQLite database file (`database.db`) is auto-created on first run.
