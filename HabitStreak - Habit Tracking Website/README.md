# HabitStreak

A simple habit tracker with streaks. Tick off today's habits, watch your streak grow, and see the last 12 weeks of every habit at a glance.

![HabitStreak screenshot](docs/screenshot.png)

## Features

- **Daily check-ins** with one tap, plus a progress ring for how many habits you have done today.
- **Streaks**: current streak, best streak and the completion rate for the last 30 days.
- **Forgiving streaks**: a streak stays alive until the end of the day, so it does not drop to 0 before you have had the chance to check in.
- **12-week heatmap** per habit. Click any past day to fix a missed check-in.
- **Timezone-aware**: the browser sends its own local date, so "today" is correct wherever you are.
- **Zero setup**: SQLite from Python's standard library, no database server or API keys.

## Tech stack

FastAPI, Pydantic, SQLite (`sqlite3`). Plain HTML, CSS and JavaScript frontend with no build step.

## Quick start (VS Code terminal)

Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install -r requirements.txt
python run.py
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open <http://127.0.0.1:8000>. Interactive API docs are at `/docs`. Press **F5** to use the "HabitStreak: run server" launch config instead. Data is saved in `data/habitstreak.db`.

## API

All endpoints accept an optional `?today=YYYY-MM-DD` (the client's local date, within one day of the server date).

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/habits` | List habits with streaks, rate and 12-week history |
| `POST` | `/api/habits` | Create a habit: `{"name": "...", "emoji": "🏃"}` |
| `PUT` | `/api/habits/{id}/days/{date}` | Mark a day done or not done: `{"done": true}` |
| `DELETE` | `/api/habits/{id}` | Delete a habit and its history |

## Project structure

```
habitstreak/
├── app/
│   ├── main.py      # FastAPI app, SQLite, serves the frontend
│   └── streaks.py   # streak and completion maths
├── frontend/        # index.html, style.css, app.js
├── tests/
└── run.py
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m unittest discover tests
```

## Notes

- Habits are daily. There are no weekly targets or reminders yet.
- There are no user accounts; anyone who can open the app sees every habit. Run it locally or add authentication before sharing it.
- The screenshot uses sample data.
