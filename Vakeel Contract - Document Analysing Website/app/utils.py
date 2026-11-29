from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException


def to_object_id(value: str) -> ObjectId:
    """Parse a Mongo id from the URL, answering 400 (not 500) when it is malformed."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status_code=400, detail=f"'{value}' is not a valid id")


def serialize(obj):
    """Recursively make a Mongo document JSON-safe (ObjectId -> str, _id -> id)."""
    if isinstance(obj, list):
        return [serialize(v) for v in obj]
    if isinstance(obj, dict):
        return {("id" if k == "_id" else k): serialize(v) for k, v in obj.items()}
    if isinstance(obj, ObjectId):
        return str(obj)
    return obj
