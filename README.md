# E-book Management System

Flask and SQLite book inventory demo. All registered users share the inventory and can edit it. Not intended for public production deployment.

## Run locally

```bash
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and register. The database is created automatically. Set SECRET_KEY in the environment for persistent sessions.
