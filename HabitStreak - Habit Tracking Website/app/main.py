import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from streaks import completion_rate, history_window, streaks

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"

SCHEMA = """
CREATE TABLE IF NOT EXISTS habits   (id INTEGER PRIMARY KEY, name TEXT NOT NULL, emoji TEXT NOT NULL DEFAULT '✅', created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checkins (habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE, day TEXT NOT NULL, PRIMARY KEY (habit_id, day));
"""

app = FastAPI(title="HabitStreak", description="Habit tracker with streaks", version="1.0.0")


@contextmanager
def conn():
    path = os.getenv("HABITSTREAK_DB", str(ROOT / "data" / "habitstreak.db"))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    c.executescript(SCHEMA)
    try:
        yield c
        c.commit()
    finally:
        c.close()


class HabitIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    emoji: str = Field("✅", max_length=8)


class DayIn(BaseModel):
    done: bool


def resolve_today(today: date | None) -> date:
    """The browser sends its own local date so streaks follow the user's timezone, not the server's."""
    server = datetime.now(timezone.utc).date()
    if today is None:
        return server
    if abs((today - server).days) > 1:
        raise HTTPException(400, "today must be within one day of the server date")
    return today


def habit_view(c, row, today: date) -> dict:
    days = {date.fromisoformat(r["day"]) for r in c.execute("SELECT day FROM checkins WHERE habit_id = ?", (row["id"],))}
    current, longest = streaks(days, today)
    since = min([date.fromisoformat(row["created_at"][:10]), *days])
    return {
        "id": row["id"], "name": row["name"], "emoji": row["emoji"],
        "current_streak": current, "longest_streak": longest, "done_today": today in days,
        "total": len(days), "rate_30": completion_rate(days, today, since),
        "history": [{"date": d.isoformat(), "done": d in days} for d in history_window(today)],
    }


def get_habit(c, hid: int):
    row = c.execute("SELECT * FROM habits WHERE id = ?", (hid,)).fetchone()
    if not row:
        raise HTTPException(404, "Habit not found")
    return row


@app.get("/api/habits")
def list_habits(today: date | None = None):
    t = resolve_today(today)
    with conn() as c:
        return [habit_view(c, r, t) for r in c.execute("SELECT * FROM habits ORDER BY id")]


@app.post("/api/habits", status_code=201)
def create_habit(body: HabitIn, today: date | None = None):
    t = resolve_today(today)
    name = body.name.strip()
    if not name:
        raise HTTPException(400, "Give the habit a name")
    with conn() as c:
        hid = c.execute("INSERT INTO habits (name, emoji, created_at) VALUES (?, ?, ?)",
                        (name, body.emoji.strip() or "✅", t.isoformat())).lastrowid
        return habit_view(c, get_habit(c, hid), t)


@app.put("/api/habits/{hid}/days/{day}")
def set_day(hid: int, day: date, body: DayIn, today: date | None = None):
    t = resolve_today(today)
    if day > t:
        raise HTTPException(400, "You can't check in for a future day")
    with conn() as c:
        row = get_habit(c, hid)
        if body.done:
            c.execute("INSERT OR IGNORE INTO checkins (habit_id, day) VALUES (?, ?)", (hid, day.isoformat()))
        else:
            c.execute("DELETE FROM checkins WHERE habit_id = ? AND day = ?", (hid, day.isoformat()))
        return habit_view(c, row, t)


@app.delete("/api/habits/{hid}")
def delete_habit(hid: int):
    with conn() as c:
        get_habit(c, hid)
        c.execute("DELETE FROM habits WHERE id = ?", (hid,))
    return {"message": "Habit deleted"}


app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(FRONTEND / "index.html")
