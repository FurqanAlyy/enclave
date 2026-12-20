"""Lifecycle of temporary guest files. Account owners are always email addresses."""
import asyncio
import logging
import re
from threading import RLock

from gridfs import GridFS
from pymongo import ReturnDocument

from app.utils.common import now

OWNER_PATTERN = r'^guest/[0-9a-f]{32}$'
# Coordinate file creation and job scheduling with cleanup in the single-worker backend.
file_lock = RLock()


def is_guest(owner):
    return isinstance(owner, str) and re.fullmatch(OWNER_PATTERN, owner) is not None


def purge_workspace(database, owner):
    if not is_guest(owner):
        raise ValueError('Expected a temporary workspace')
    with file_lock:
        storage = GridFS(database)
        for record in database.documents.find({'owner': owner}, {'_id': 1}):
            # A running job finishes first. A later sweep retries that document.
            doc = database.documents.find_one_and_update(
                {'_id': record['_id'], 'owner': owner, 'status': {'$ne': 'Processing'}},
                {'$set': {'status': 'Deleting'}}, return_document=ReturnDocument.AFTER)
            if doc is None:
                continue
            for collection in ('document_pages', 'extracted_fields', 'document_chunks', 'processing_jobs'):
                database[collection].delete_many({'document_id': doc['_id']})
            storage.delete(doc.get('gridfs_id') or doc['_id'])
            database.documents.delete_one({'_id': doc['_id'], 'owner': owner})


def sweep(database):
    for owner in database.documents.distinct('owner', {'owner': {'$regex': OWNER_PATTERN}}):
        if not database.sessions.find_one({'guest_owner': owner, 'expires': {'$gt': now()}}, {'_id': 1}):
            purge_workspace(database, owner)


async def cleanup_loop(get_database):
    while True:
        try:
            await asyncio.to_thread(lambda: sweep(get_database()))
        except Exception:
            logging.exception('Temporary workspace cleanup will retry')
        await asyncio.sleep(60)
