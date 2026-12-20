from functools import lru_cache
from fastapi import HTTPException
from pymongo import MongoClient, ASCENDING, TEXT
from gridfs import GridFS
from app.config import settings

@lru_cache
def client():
    if not settings.mongodb_uri:
        raise HTTPException(503, 'Set MONGODB_URI in backend/.env to connect your document library.')
    return MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)

def db():
    return client()[settings.mongodb_db_name]

def fs():
    return GridFS(db())

def initialize():
    d = db()
    d.sessions.create_index('expires', expireAfterSeconds=0)
    d.auth_limits.create_index('expires', expireAfterSeconds=0)
    d.documents.create_index([('owner', 1), ('sha256', 1)], unique=True)
    if 'sha256_1' in d.documents.index_information():
        d.documents.drop_index('sha256_1')
    d.documents.create_index([('category', ASCENDING), ('created_at', ASCENDING)])
    d.documents.create_index('status')
    d.documents.create_index([('text', TEXT), ('filename', TEXT)])
    d.document_pages.create_index([('document_id', 1), ('page', 1)], unique=True)
    d.extracted_fields.create_index([('kind', 1), ('normalized', 1)])
    d.extracted_fields.create_index('document_id')
    d.document_chunks.create_index([('text', TEXT)])
    d.document_chunks.create_index('document_id')
    d.processing_jobs.create_index('document_id', unique=True)
    d.chat_history.create_index([('conversation_id', 1), ('created_at', 1)])
