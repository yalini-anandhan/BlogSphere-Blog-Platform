# TaskFlow — Task Management Application

A responsive task manager built with Python Flask, SQLite, HTML, CSS and JavaScript.

## Features
- User registration and login
- Password hashing with Werkzeug
- User-specific task access
- Create, edit, delete and complete tasks
- Task priority and due dates
- Responsive dashboard

## Run locally
1. `py -m venv .venv`
2. PowerShell: `.venv\\Scripts\\Activate.ps1`
3. `pip install -r requirements.txt`
4. `python app.py`
5. Open http://127.0.0.1:5000

## Render deployment
Build command: `pip install -r requirements.txt`
Start command: `gunicorn app:app`
Set a unique `SECRET_KEY` environment variable. For persistent SQLite data, attach a disk at `/var/data` and set `DATABASE_PATH=/var/data/taskflow.db`.

## Security note
This is an educational project. Add CSRF protection, rate limiting, secure cookie settings, email verification and account recovery before production use.
