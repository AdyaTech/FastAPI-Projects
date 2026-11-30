import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from settle import settle_up, split_equal

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"

SCHEMA = """
CREATE TABLE IF NOT EXISTS groups   (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS members  (id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    description TEXT NOT NULL, amount INTEGER NOT NULL, paid_by INTEGER NOT NULL REFERENCES members(id),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS splits   (expense_id INTEGER NOT NULL REFERENCES expenses(id) ON DELETE CASCADE,
    member_id INTEGER NOT NULL REFERENCES members(id), share INTEGER NOT NULL);
"""

app = FastAPI(title="SplitLedger", description="Split group expenses and settle up", version="1.0.0")


@contextmanager
def conn():
    path = os.getenv("SPLITLEDGER_DB", str(ROOT / "data" / "splitledger.db"))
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


class GroupIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    members: list[str] = Field(min_length=2, max_length=20)


class ExpenseIn(BaseModel):
    description: str = Field(min_length=1, max_length=80)
    amount: float = Field(gt=0, le=10_000_000, description="Rupees")
    paid_by: int
    split_among: list[int] | None = Field(None, description="Member ids sharing equally (default: everyone)")
    exact: dict[int, float] | None = Field(None, description="Custom rupee amount per member; must add up to amount")


def get_group(c, gid: int):
    g = c.execute("SELECT id, name FROM groups WHERE id = ?", (gid,)).fetchone()
    if not g:
        raise HTTPException(404, "Group not found")
    return g


def group_detail(c, gid: int) -> dict:
    g = get_group(c, gid)
    members = [dict(r) for r in c.execute("SELECT id, name FROM members WHERE group_id = ? ORDER BY id", (gid,))]
    balances = {m["id"]: 0 for m in members}
    expenses = []
    for e in c.execute("SELECT * FROM expenses WHERE group_id = ? ORDER BY id DESC", (gid,)):
        shares = {r["member_id"]: r["share"] for r in c.execute("SELECT member_id, share FROM splits WHERE expense_id = ?", (e["id"],))}
        balances[e["paid_by"]] += e["amount"]
        for m, s in shares.items():
            balances[m] -= s
        expenses.append({"id": e["id"], "description": e["description"], "amount": e["amount"], "paid_by": e["paid_by"],
                         "created_at": e["created_at"], "shares": shares})
    return {"id": g["id"], "name": g["name"], "members": members, "expenses": expenses,
            "balances": balances, "settlements": settle_up(balances)}


@app.get("/api/groups")
def list_groups():
    with conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT g.id, g.name, (SELECT COUNT(*) FROM members WHERE group_id = g.id) AS members FROM groups g ORDER BY g.id DESC")]


@app.post("/api/groups", status_code=201)
def create_group(body: GroupIn):
    names = [n.strip() for n in body.members if n.strip()]
    if len(names) < 2 or len({n.lower() for n in names}) != len(names):
        raise HTTPException(400, "Add at least two members with different names")
    with conn() as c:
        gid = c.execute("INSERT INTO groups (name) VALUES (?)", (body.name.strip(),)).lastrowid
        c.executemany("INSERT INTO members (group_id, name) VALUES (?, ?)", [(gid, n) for n in names])
        return group_detail(c, gid)


@app.get("/api/groups/{gid}")
def read_group(gid: int):
    with conn() as c:
        return group_detail(c, gid)


@app.delete("/api/groups/{gid}")
def delete_group(gid: int):
    with conn() as c:
        get_group(c, gid)
        c.execute("DELETE FROM groups WHERE id = ?", (gid,))
    return {"message": "Group deleted"}


@app.post("/api/groups/{gid}/expenses", status_code=201)
def add_expense(gid: int, body: ExpenseIn):
    total = round(body.amount * 100)
    with conn() as c:
        get_group(c, gid)
        valid = {r["id"] for r in c.execute("SELECT id FROM members WHERE group_id = ?", (gid,))}
        if body.paid_by not in valid:
            raise HTTPException(400, "paid_by is not a member of this group")
        if body.exact:
            shares = {m: round(a * 100) for m, a in body.exact.items()}
            if sum(shares.values()) != total:
                raise HTTPException(400, "Exact amounts must add up to the total")
        else:
            ids = body.split_among or sorted(valid)
            if not ids or len(set(ids)) != len(ids):
                raise HTTPException(400, "split_among must list each member once")
            shares = split_equal(total, ids)
        if not set(shares) <= valid:
            raise HTTPException(400, "Everyone in the split must be a member of this group")
        eid = c.execute("INSERT INTO expenses (group_id, description, amount, paid_by) VALUES (?, ?, ?, ?)",
                        (gid, body.description.strip(), total, body.paid_by)).lastrowid
        c.executemany("INSERT INTO splits (expense_id, member_id, share) VALUES (?, ?, ?)", [(eid, m, s) for m, s in shares.items()])
        return group_detail(c, gid)


@app.delete("/api/groups/{gid}/expenses/{eid}")
def delete_expense(gid: int, eid: int):
    with conn() as c:
        get_group(c, gid)
        if not c.execute("DELETE FROM expenses WHERE id = ? AND group_id = ?", (eid, gid)).rowcount:
            raise HTTPException(404, "Expense not found")
        return group_detail(c, gid)


app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(FRONTEND / "index.html")
