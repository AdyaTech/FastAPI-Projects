from fastapi import APIRouter, HTTPException

from config import GEMINI_API_KEY
from database import analysis_collection, contracts_collection
from service.gemini_analyse import AnalysisError, analyze_contract
from utils import serialize, to_object_id

router = APIRouter(
    prefix="/analysis",
    tags=["analysis"],
)


@router.post("/analyse/{contract_id}")
async def analyse_contract(contract_id: str):
    """Analyze a contract using AI and return insights."""
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY is not configured. Add it to the .env file.")

    oid = to_object_id(contract_id)
    contract = contracts_collection.find_one({"_id": oid})
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    if not contract.get("text_content"):
        raise HTTPException(status_code=400, detail="Contract has no text content to analyze")

    contracts_collection.update_one({"_id": oid}, {"$set": {"status": "analyzing"}})
    try:
        result = await analyze_contract(contract_id, contract["text_content"])
    except AnalysisError as exc:
        contracts_collection.update_one({"_id": oid}, {"$set": {"status": "error"}})
        raise HTTPException(status_code=502, detail=str(exc))

    insert_result = analysis_collection.insert_one(result.model_dump())
    result.id = str(insert_result.inserted_id)
    contracts_collection.update_one({"_id": oid}, {"$set": {"status": "analyzed"}})

    return {"message": "Contract analyzed successfully", "analysis": result.model_dump(), "id": result.id}


@router.get("/")
def list_analyses():
    """List all analyses performed."""
    return {"analyses": [serialize(doc) for doc in analysis_collection.find({})]}


@router.get("/contract/{contract_id}")
async def get_analyses_for_contract(contract_id: str):
    """Get all analyses for a specific contract (newest first)."""
    docs = analysis_collection.find({"contract_id": contract_id}).sort("analysis_date", -1)
    analyses = [serialize(doc) for doc in docs]
    return {"analyses": analyses, "total": len(analyses)}


@router.get("/{analysis_id}")
def get_analysis(analysis_id: str):
    """Retrieve the results of a specific analysis by ID."""
    analysis = analysis_collection.find_one({"_id": to_object_id(analysis_id)})
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return {"analysis": serialize(analysis)}
