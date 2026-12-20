from contextlib import nullcontext
from app.services.guests import file_lock, is_guest
from pathlib import Path
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from bson import ObjectId
from app.database import db, fs
from app.config import settings
from app.services.duplicate import file_hash
from app.utils.common import now, public

def validate_file(filename, data):
    suffix = Path(filename).suffix.lower()
    if suffix not in {'.pdf', '.png', '.jpg', '.jpeg'}: raise HTTPException(415, 'Supported files: PDF, PNG and JPEG')
    if not data: raise HTTPException(422, 'The file is empty')
    if len(data) > settings.max_file_size_mb * 1024 * 1024: raise HTTPException(413, 'File exceeds the configured size limit')
    if suffix == '.pdf':
        if not data.startswith(b'%PDF-'): raise HTTPException(415, 'Invalid PDF signature')
        return 'application/pdf'
    try:
        with Image.open(BytesIO(data)) as im:
            if im.format not in {'PNG', 'JPEG'}: raise ValueError('Unsupported image')
            if (suffix == '.png') != (im.format == 'PNG'): raise ValueError('Extension does not match image')
            im.verify()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(415, 'Invalid image contents')
    return 'image/png' if suffix == '.png' else 'image/jpeg'

def ingest(filename, data, owner=None):
    with file_lock if is_guest(owner) else nullcontext():
        return _ingest(filename, data, owner)

def _ingest(filename, data, owner):
    mime = validate_file(filename, data)
    d = db(); digest = file_hash(data); doc_id = ObjectId()
    record = {'_id': doc_id, 'filename': Path(filename.replace('\\','/')).name[:240], 'owner': owner, 'sha256': digest,
              'size': len(data), 'mime_type': mime, 'status': 'Pending', 'category': 'Other',
              'created_at': now(), 'updated_at': now(), 'duplicate_count': 0}
    try: d.documents.insert_one(record)
    except DuplicateKeyError:
        existing = d.documents.find_one_and_update({'owner': owner, 'sha256': digest}, {'$inc': {'duplicate_count': 1}})
        return {'duplicate': True, 'document': public(existing)}
    grid_id = None
    try:
        grid_id = fs().put(data, _id=doc_id, filename=record['filename'], content_type=mime)
        d.documents.update_one({'_id': doc_id}, {'$set': {'gridfs_id': grid_id}})
        d.processing_jobs.insert_one({'document_id': doc_id, 'status': 'Pending', 'progress': 0, 'updated_at': now()})
    except Exception:
        if grid_id: fs().delete(grid_id)
        d.documents.delete_one({'_id': doc_id})
        raise
    return {'duplicate': False, 'document': public(record)}
