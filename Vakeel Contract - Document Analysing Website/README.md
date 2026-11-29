# Vakeel Contracts

AI contract review for Indian law. Upload an NDA, service agreement or employment contract and get a plain-language summary, the key clauses explained, and a list of risks with suggested fixes, powered by Google Gemini.

![Vakeel Contracts screenshot](docs/screenshot.png)

## Features

- **Upload PDF or TXT** contracts (up to 10 MB); text is extracted automatically.
- **AI analysis** with Gemini: summary, contract type, key clauses (standard vs unusual), risk flags rated low to critical, and recommendations.
- **Overall risk stamp** so you see the verdict at a glance.
- **History**: every analysis is stored in MongoDB and can be reopened later.
- **Clear errors**: bad file types, invalid ids, an unreachable database or a failed AI call all return a readable message instead of a crash.
- **One process**: FastAPI serves both the REST API and the web UI.

## Tech stack

FastAPI, MongoDB (pymongo), Google Gemini (`google-genai`), pypdf. Plain HTML, CSS and JavaScript frontend, no build step.

## Quick start (VS Code terminal)

You need Python 3.10+ and Docker (for MongoDB). Open the folder in VS Code, then **Terminal → New Terminal**.

```bash
docker compose up -d                 # starts MongoDB
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                 # then add your GEMINI_API_KEY
python run.py
```

Open <http://127.0.0.1:8000>, upload `samples/sample_nda.txt` and click **Analyse with Gemini**. Interactive API docs are at `/docs`, and `/health` reports whether MongoDB and the Gemini key are set up. You can also press **F5** to run the "Vakeel: run server" launch config.

## Configuration

Create a `.env` file in the project root:

| Variable | Description |
| --- | --- |
| `GEMINI_API_KEY` | Get one at <https://aistudio.google.com/apikey> |
| `MONGODB_URI` | Defaults to the MongoDB in `docker-compose.yml` |
| `GEMINI_MODEL` | Optional. Defaults to `gemini-3.5-flash`; change it if Google retires the name |

## API

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/contracts/upload` | Upload a PDF or TXT contract |
| `GET` | `/contracts/` | List contracts |
| `GET` | `/contracts/{id}` | Get one contract |
| `DELETE` | `/contracts/{id}` | Delete a contract, its file and its analyses |
| `POST` | `/analysis/analyse/{contract_id}` | Analyse a contract with Gemini |
| `GET` | `/analysis/{analysis_id}` | Get one analysis |
| `GET` | `/analysis/contract/{contract_id}` | All analyses for a contract |
| `GET` | `/health` | Database and AI configuration status |

## Project structure

```
vaken-contract-api/
├── app/
│   ├── main.py            # FastAPI app, serves the frontend
│   ├── config.py          # loads .env
│   ├── database.py        # MongoDB collections
│   ├── models.py          # Pydantic models
│   ├── routes/            # contracts.py, analysis.py
│   └── service/           # document_parser, gemini_analyse, prompt
├── frontend/              # index.html, style.css, app.js
├── samples/sample_nda.txt
├── tests/test_api.py
├── docker-compose.yml     # MongoDB
└── run.py                 # python run.py
Formation of AI:
Schematic plan: File recognition status can be improved by constant analysis (Characters shown in contract_routes)
```

## Tests

No MongoDB or API key needed (uses an in-memory database and a fake AI):

```bash
pip install -r requirements-dev.txt
python -m unittest discover tests
```

## Notes

- Scanned or image-only PDFs are not supported (no OCR); the upload is rejected with a message.
- Only the first 30,000 characters of a contract are sent to the model.
- The screenshot above uses a pre-written sample analysis of `samples/sample_nda.txt`, not a live Gemini call.
- This is an aid for reading contracts, not legal advice. Have a lawyer review anything important.
- The bundled `docker-compose.yml` uses a simple password and is meant for local development only.
