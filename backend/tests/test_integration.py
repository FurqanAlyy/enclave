"""Real MongoDB integration. Never connects to the application's database.
Set MONGODB_TEST_URI to opt in; an isolated random database is removed afterward.
"""
import os
import uuid
from io import BytesIO
from PIL import Image
import pytest
from pymongo import MongoClient
from bson import ObjectId
from gridfs import GridFS
from app.services import ingestion, search as search_service
from app.schemas.models import SearchRequest
from app.database import initialize

pytestmark=pytest.mark.integration

@pytest.fixture
def database(monkeypatch):
    uri=os.getenv('MONGODB_TEST_URI')
    if not uri:pytest.skip('MONGODB_TEST_URI is not configured')
    client=MongoClient(uri,serverSelectionTimeoutMS=5000)
    client.admin.command('ping')  # configured-but-broken credentials fail, never silently skip
    name='enclave_test_'+uuid.uuid4().hex
    database=client[name]
    import app.database as connection
    monkeypatch.setattr(connection,'db',lambda:database)
    monkeypatch.setattr(ingestion,'db',lambda:database)
    monkeypatch.setattr(ingestion,'fs',lambda:GridFS(database))
    monkeypatch.setattr(search_service,'db',lambda:database)
    initialize()
    try:yield database
    finally:client.drop_database(name);client.close()

def test_gridfs_duplicate_and_keyword_metadata_search(database):
    stream=BytesIO();Image.new('RGB',(20,20),'white').save(stream,format='PNG');payload=stream.getvalue()
    first=ingestion.ingest('invoice.png',payload);second=ingestion.ingest('renamed.png',payload)
    assert not first['duplicate'] and second['duplicate']
    assert first['document']['id']==second['document']['id']
    doc=database.documents.find_one()
    assert GridFS(database).get(doc['gridfs_id']).read()==payload
    assert database.fs.files.count_documents({})==1
    database.documents.update_one({'_id':doc['_id']},{'$set':{'text':'Payment terms net thirty days','category':'Invoice','status':'Completed'}})
    result=search_service.search(SearchRequest(query='payment',category='Invoice'))
    assert result['total']==1 and result['items'][0]['filename']=='invoice.png'
    assert search_service.search(SearchRequest(query='payment',category='Receipt'))['total']==0


def test_private_accounts_and_recovery(database, monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.routes import api, auth
    from app.services import rag

    for module in (api, auth, rag):
        monkeypatch.setattr(module, 'db', lambda: database)
    monkeypatch.setattr(api, 'fs', lambda: GridFS(database))
    monkeypatch.setattr(api, 'process', lambda document_id: None)
    headers = {'X-Enclave-Request': '1'}
    alice = TestClient(app, headers=headers)
    bob = TestClient(app, headers=headers)
    guest = TestClient(app, headers=headers)
    account = {'email':'Alice@example.org', 'password':'long enough for testing'}
    assert guest.get('/api/documents').status_code == 401
    assert TestClient(app).post('/api/auth/signup', json=account).status_code == 403
    created = alice.post('/api/auth/signup', json=account)
    assert created.status_code == 201
    assert 'HttpOnly' in created.headers['set-cookie']
    recovery_key = created.json()['recovery_key']
    assert alice.get('/api/auth/me').json() == {'email':'alice@example.org'}
    assert guest.post('/api/auth/signup', json=account).status_code == 409
    assert guest.post('/api/auth/signin', json={**account, 'password':'incorrect'}).status_code == 401
    assert bob.post('/api/auth/signup', json={**account,'email':'bob@example.org'}).status_code == 201

    files = {'files':('terms.pdf', b'%PDF-private terms')}
    uploaded = alice.post('/api/documents/upload', files=files).json()['items'][0]
    doc = uploaded['document']['id']
    database.documents.update_one({'_id':ObjectId(doc)}, {'$set':{'status':'Completed','text':'unique evidence'}})
    database.documents.insert_one({'filename':'legacy.pdf','sha256':'legacy','status':'Completed'})
    assert alice.get('/api/stats').json()['total'] == 1
    assert bob.get('/api/stats').json()['total'] == 0
    assert bob.get('/api/documents').json()['items'] == []
    assert bob.get('/api/document-options').json()['total'] == 0
    assert alice.get('/api/document-options?q=RMS.P').json()['items'] == [{'id':doc,'filename':'terms.pdf'}]
    for path in ('', '/download', '/export', '/status', '/pages/1/preview'):
        assert bob.get(f'/api/documents/{doc}{path}').status_code == 404
    assert bob.post(f'/api/documents/{doc}/reprocess').status_code == 404
    assert bob.delete(f'/api/documents/{doc}').status_code == 404
    assert bob.patch(f'/api/documents/{doc}/fields/{doc}',json={'value':'changed'}).status_code == 404
    for mode in ('keyword','semantic'):
        assert bob.post('/api/search', json={'query':'evidence','mode':mode,'document_ids':[doc],
                                             '_owner':'alice@example.org'}).json()['items'] == []
    question = {'question':'count documents','conversation_id':'shared','document_ids':[doc]}
    assert '1 documents' in alice.post('/api/chat',json=question).json()['answer']
    assert bob.get('/api/chat/shared').json()['items'] == []
    assert bob.get('/api/conversations').json()['items'] == []
    assert alice.get('/api/conversations').json()['items'][0]['id'] == 'shared'
    assert '0 documents' in bob.post('/api/chat',json=question).json()['answer']
    assert len(alice.get('/api/chat/shared').json()['items']) == 1
    other = bob.post('/api/documents/upload',files=files).json()['items'][0]
    assert not other['duplicate'] and other['document']['id'] != doc
    assert alice.post('/api/documents/upload',files=files).json()['items'][0]['duplicate']
    assert alice.get(f'/api/documents/{doc}/download').content == b'%PDF-private terms'

    reset = {**account,'password':'a replacement password','recovery_key':recovery_key}
    assert guest.post('/api/auth/recover',json=reset).status_code == 200
    assert alice.get('/api/auth/me').status_code == 401
    assert guest.post('/api/auth/recover',json=reset).status_code == 400
    assert alice.post('/api/auth/signin',json=account).status_code == 401
    assert alice.post('/api/auth/signin',json={**account,'password':reset['password']}).status_code == 200
    assert alice.get('/api/stats').json()['total'] == 1
    session = alice.cookies.get(auth.COOKIE)
    assert alice.post('/api/auth/signout').status_code == 200
    alice.cookies.set(auth.COOKIE, session)
    assert alice.get('/api/auth/me').status_code == 401


def test_review_page_preview_and_keyword_source(database, monkeypatch):
    import pymupdf
    from app.routes import api
    from fastapi import HTTPException

    monkeypatch.setattr(api, 'db', lambda: database)
    monkeypatch.setattr(api, 'fs', lambda: GridFS(database))
    owner = 'review@example.test'
    with pymupdf.open() as pdf:
        for text in ('First page', 'Delivery expected January 10'):
            pdf.new_page().insert_text((32,50),text)
        stored = ingestion.ingest('review.pdf', pdf.tobytes(), owner)
    document_id = stored['document']['id']
    doc = ObjectId(document_id)
    database.documents.update_one({'_id':doc},{'$set':{'text':'First page Delivery expected January 10'}})
    database.document_pages.insert_many([
        {'document_id':doc,'page':1,'text':'First page'},
        {'document_id':doc,'page':2,'text':'Delivery expected January 10'}
    ])
    field = database.extracted_fields.insert_one({'document_id':doc,'page':2,'value':'January 10',
                                                   'supporting_text':'Delivery expected January 10'})
    result = api.search_api(SearchRequest(query='delivery'),owner)['items'][0]
    assert result['page'] == 2 and 'Delivery expected' in result['snippet']
    preview = api.page_preview(document_id,2,owner)
    thumbnail = api.page_preview(document_id,2,owner,thumbnail=True)
    marked = api.page_preview(document_id,2,owner,field_id=str(field.inserted_id))
    assert Image.open(BytesIO(thumbnail.body)).width < Image.open(BytesIO(preview.body)).width
    assert preview.body != marked.body
    with pytest.raises(HTTPException) as error:
        api.page_preview(document_id,3,owner)
    assert error.value.status_code == 404


def test_guest_lifecycle_and_history(database, monkeypatch):
    from datetime import timedelta
    from fastapi.testclient import TestClient
    from app.main import app
    from app.routes import api, auth
    from app.services import guests, rag
    from app.utils.common import now

    for module in (auth, api, rag):
        monkeypatch.setattr(module, 'db', lambda: database)
    monkeypatch.setattr(api, 'process', lambda _: None)
    headers = {'X-Enclave-Request':'1'}
    first, second = (TestClient(app, headers=headers) for _ in range(2))
    for visitor in (first, second):
        start = visitor.post('/api/auth/guest')
        assert start.json() == {'email':None,'guest':True}
        assert 'Max-Age' not in start.headers['set-cookie']
    assert database.accounts.count_documents({}) == 0
    assert first.post('/api/auth/guest').json()['guest']
    assert database.sessions.count_documents({}) == 2
    upload = {'files':('contract.pdf', b'%PDF-temporary')}
    def add(visitor):
        response = visitor.post('/api/documents/upload',files=upload)
        return ObjectId(response.json()['items'][0]['document']['id'])
    document = add(first)
    other = add(second)
    assert document != other
    assert second.get(f'/api/documents/{document}').status_code == 404
    query = {'question':'Count documents','conversation_id':'guest-thread'}
    assert first.post('/api/chat',json=query).json()['mode'] == 'database'
    assert database.chat_history.count_documents({}) == 0
    assert first.get('/api/chat/guest-thread').json()['items'] == []
    assert first.get('/api/conversations').json()['items'] == []

    children = ['document_pages','extracted_fields','document_chunks']
    for collection in children:
        database[collection].insert_one({'document_id':document,'page':1})
    assert first.post('/api/auth/signout').status_code == 200
    assert first.get('/api/documents').status_code == 401
    assert database.documents.find_one({'_id':document}) is None
    for collection in children + ['processing_jobs']:
        assert database[collection].count_documents({'document_id':document}) == 0
    assert not GridFS(database).exists(document)
    assert database.fs.chunks.count_documents({'files_id':document}) == 0
    assert second.get('/api/documents').json()['total'] == 1

    # Expiry denies access immediately; an in-flight job is cleaned after it finishes.
    database.sessions.update_many({}, {'$set':{'expires':now()-timedelta(seconds=1)}})
    assert second.get('/api/documents').status_code == 401
    database.documents.update_one({'_id':other},{'$set':{'status':'Processing'}})
    guests.sweep(database)
    assert database.documents.find_one({'_id':other})
    database.documents.update_one({'_id':other},{'$set':{'status':'Completed'}})
    guests.sweep(database)
    assert not GridFS(database).exists(other)
    assert database.documents.count_documents({}) == 0

    second.post('/api/auth/guest')
    temporary = add(second)
    signup = second.post('/api/auth/signup',json={'email':'guest/user@example.org','password':'saved account password'})
    assert signup.status_code == 201
    assert not GridFS(database).exists(temporary)
    assert second.post('/api/auth/guest').json() == {'email':'guest/user@example.org'}
    second.post('/api/chat',json=query)
    assert database.chat_history.count_documents({'owner':'guest/user@example.org'}) == 1


def test_saved_chat_sidebar_paginates_by_account(database, monkeypatch):
    from datetime import timedelta
    from app.routes import api
    from app.utils.common import now
    monkeypatch.setattr(api, 'db', lambda:database)
    owner = 'reader@example.org'
    start = now()
    records = [{'owner':owner,'conversation_id':str(i),'question':f'Question {i}',
                'created_at':start+timedelta(seconds=i)} for i in range(51)]
    records.extend([
        {'owner':owner,'conversation_id':'0','question':'Follow-up','created_at':start+timedelta(minutes=2)},
        {'owner':'other@example.org','conversation_id':'private','question':'Hidden','created_at':start}])
    database.chat_history.insert_many(records)
    recent = api.conversations(owner,1)
    assert recent['has_more'] and len(recent['items']) == 50
    assert recent['items'][0]['question'] == 'Question 0'
    older = api.conversations(owner,2)
    assert not older['has_more'] and [t['id'] for t in older['items']] == ['1']
    assert [m['question'] for m in api.history('0',owner)['items']] == ['Question 0','Follow-up']
