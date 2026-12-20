from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException

def now(): return datetime.now(timezone.utc)

def oid(value):
    if not ObjectId.is_valid(value): raise HTTPException(422, 'Invalid document or field ID')
    return ObjectId(value)

def public(value):
    if isinstance(value, ObjectId): return str(value)
    if isinstance(value, datetime): return value.isoformat()
    if isinstance(value, dict): return {('id' if k == '_id' else k): public(v) for k,v in value.items() if k != 'embedding'}
    if isinstance(value, list): return [public(v) for v in value]
    return value
