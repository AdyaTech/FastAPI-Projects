from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pymongo.errors import PyMongoError

from config import FRONTEND_DIR, GEMINI_API_KEY, GEMINI_MODEL
from database import client, init_db
from routes.analysis import router as analysis_router
from routes.contracts import router as contracts_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        init_db()
    except PyMongoError:
        print("\n  WARNING: cannot reach MongoDB. Start it with:  docker compose up -d\n")
    if not GEMINI_API_KEY:
        print("\n  WARNING: GEMINI_API_KEY is not set in .env, analysis will be unavailable.\n")
    yield


app = FastAPI(
    title="Vakeel Contracts API",
    description="AI-Powered Contract Analysis using Gemini",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(PyMongoError)
async def mongo_unavailable(request: Request, exc: PyMongoError):
    return JSONResponse(
        status_code=503,
        content={"detail": "Database unavailable. Is MongoDB running? Try: docker compose up -d"},
    )


@app.get("/api", tags=["Info"])
async def api_info():
    return {
        "app": "Vakeel Contracts API",
        "version": "1.0.0",
        "endpoints": {
            "POST /contracts/upload": "Upload a PDF or TXT contract for analysis",
            "GET /contracts/": "Retrieve a list of all uploaded contracts",
            "GET /contracts/{id}": "Retrieve details of a specific contract by ID",
            "DELETE /contracts/{id}": "Delete a contract and its analyses",
            "POST /analysis/analyse/{contract_id}": "Analyze a contract using AI and return insights",
            "GET /analysis/{analysis_id}": "Retrieve the results of a specific analysis by ID",
            "GET /analysis/contract/{contract_id}": "Retrieve all analyses performed for a specific contract",
            "GET /health": "Check database and AI configuration",
        },
    }


@app.get("/health", tags=["Info"])
async def health():
    try:
        client.admin.command("ping")
        database = "ok"
    except PyMongoError:
        database = "unreachable"
    return {"database": database, "gemini_key_configured": bool(GEMINI_API_KEY), "model": GEMINI_MODEL}


app.include_router(contracts_router)
app.include_router(analysis_router)

# Frontend: index at "/", assets under "/static"
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(FRONTEND_DIR / "index.html")
