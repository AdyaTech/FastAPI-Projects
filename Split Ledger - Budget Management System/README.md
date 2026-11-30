# SplitLedger

Split group expenses and settle up. Add what everyone paid, and SplitLedger works out who owes whom and the short list of payments that squares everything up.

![SplitLedger screenshot](docs/screenshot.png)

## Features

- **Groups** with 2 to 20 members.
- **Equal splits** among everyone or just some members, plus **exact amounts** through the API.
- **Live balances** showing who gets money back and who owes.
- **Settle up** suggestions: at most one payment fewer than the number of people.
- **Paise-accurate**: money is stored as integers, and leftover paise are shared out fairly, so totals always add up.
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

Open <http://127.0.0.1:8000>. Interactive API docs are at `/docs`. Press **F5** to use the "SplitLedger: run server" launch config instead. Data is saved in `data/splitledger.db`.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/groups` | List groups |
| `POST` | `/api/groups` | Create a group: `{"name", "members": [...]}` |
| `GET` | `/api/groups/{id}` | Group with expenses, balances and settlements |
| `DELETE` | `/api/groups/{id}` | Delete a group |
| `POST` | `/api/groups/{id}/expenses` | Add an expense (returns the updated group) |
| `DELETE` | `/api/groups/{id}/expenses/{eid}` | Delete an expense |

Amounts in requests are rupees; amounts in responses are paise. Example expense:

```json
{ "description": "Dinner", "amount": 5400, "paid_by": 3, "split_among": [1, 2, 3, 4] }
```

Use `"exact": {"1": 70, "3": 30}` instead of `split_among` for custom amounts that add up to the total.

## Project structure

```
splitledger/
├── app/
│   ├── main.py      # FastAPI app, SQLite, serves the frontend
│   └── settle.py    # splitting and settle-up logic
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

- Currency is fixed to Indian rupees (₹).
- There are no user accounts; anyone who can open the app sees every group. Run it locally or add authentication before sharing it.
- The screenshot uses sample data.
