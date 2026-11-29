import os
import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile

from config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB, UPLOAD_DIR
from database import analysis_collection, contracts_collection
from models import Contact
from service.document_parser import extract_text
from utils import serialize, to_object_id

router = APIRouter(
    prefix="/contracts",
    tags=["contracts"],
)


@router.post("/upload")
async def upload_contract(file: UploadFile = File(...)):
    """Upload a PDF or TXT contract for analysis."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="File type not allowed. Upload a .pdf or .txt file.")

    content = await file.read()
    if len(content) / (1024 * 1024) > MAX_FILE_SIZE_MB:
        raise HTTPException(status_code=400, detail=f"File size exceeds the maximum limit of {MAX_FILE_SIZE_MB} MB")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(file_path, "wb") as f:
        f.write(content)

    try:
        parsed = extract_text(file_path)
    except Exception:
        os.remove(file_path)
        raise HTTPException(status_code=422, detail="Could not read this file. Is it a valid, unencrypted PDF or text file?")

    if not parsed["text"]:
        os.remove(file_path)
        raise HTTPException(status_code=422, detail="No text found. Scanned/image-only PDFs are not supported.")

    contract = Contact(
        filename=unique_name,
        original_name=file.filename,
        text_content=parsed["text"],
        page_count=parsed["page_count"],
        word_count=parsed["word_count"],
    )
    result = contracts_collection.insert_one(contract.model_dump())
    contract.id = str(result.inserted_id)

    return {
        "message": "File uploaded and processed successfully",
        "contract": contract.model_dump(),
        "id": contract.id,
    }


@router.get("/")
async def list_contracts():
    """List all uploaded contracts (newest first, without the full text)."""
    docs = contracts_collection.find({}, {"text_content": 0}).sort("upload_date", -1)
    return {"contracts": [serialize(doc) for doc in docs]}


@router.get("/{contract_id}")
async def get_contract(contract_id: str):
    """Retrieve a specific contract by its ID."""
    doc = contracts_collection.find_one({"_id": to_object_id(contract_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Contract not found")
    return {"contract": serialize(doc)}


@router.delete("/{contract_id}")
async def delete_contract(contract_id: str):
    """Delete a contract, its stored file and its analyses."""
    oid = to_object_id(contract_id)
    doc = contracts_collection.find_one_and_delete({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Contract not found")
    analysis_collection.delete_many({"contract_id": contract_id})
    try:
        os.remove(os.path.join(UPLOAD_DIR, doc["filename"]))
    except OSError:
        pass
    return {"message": "Contract deleted"}
