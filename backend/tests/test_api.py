from unittest.mock import MagicMock
import pytest
from httpx import AsyncClient, ASGITransport
from bson import ObjectId
from app.main import app
from app.routes import api as routes

pytestmark = pytest.mark.anyio

@pytest.fixture
def anyio_backend(): return 'asyncio'

@pytest.fixture
async def client():
    # Unit-level ASGI HTTP tests: explicit database mocks, no network or lifespan.
    from app.routes.auth import current_user
    app.dependency_overrides[current_user] = lambda: "unit@example.test"
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test',headers={'X-Enclave-Request':'1'}) as client:
        try: yield client
        finally: app.dependency_overrides.pop(current_user)

async def test_health_without_database(client,monkeypatch):
    monkeypatch.setattr(routes,'db',MagicMock(side_effect=RuntimeError('offline')))
    response=await client.get('/api/health')
    assert response.status_code==200
    assert response.json()['database'] is False

async def test_swagger_and_validation(client):
    assert (await client.get('/docs')).status_code==200
    assert (await client.get('/openapi.json')).status_code==200
    response=await client.post('/api/search',json={'page':0,'mode':'arbitrary'})
    assert response.status_code==422
    assert response.json()['error']['details']
    assert (await client.post('/api/chat',json={'question':'','conversation_id':'test'})).status_code==422

async def test_invalid_upload_returns_per_file_error(client):
    response=await client.post('/api/documents/upload',files=[('files',('bad.exe',b'bad','application/octet-stream'))])
    assert response.status_code==201
    assert response.json()['items'][0]['status_code']==415

async def test_upload_schedules_only_new_files(client,monkeypatch):
    document={'id':str(ObjectId()),'filename':'test.pdf'}
    monkeypatch.setattr(routes,'ingest',lambda name,data,owner:{'duplicate':name=='duplicate.pdf','document':document})
    process=MagicMock();monkeypatch.setattr(routes,'process',process)
    response=await client.post('/api/documents/upload',files=[('files',('new.pdf',b'%PDF-new')),('files',('duplicate.pdf',b'%PDF-new'))])
    assert response.status_code==201
    assert len(response.json()['items'])==2
    process.assert_called_once()

async def test_delete_cascades_and_clears_history(client,monkeypatch):
    doc_id=ObjectId();database=MagicMock();storage=MagicMock()
    document={'_id':doc_id,'gridfs_id':ObjectId(),'status':'Completed'}
    database.documents.find_one.return_value=document;database.documents.find_one_and_update.return_value=document
    monkeypatch.setattr(routes,'db',lambda:database);monkeypatch.setattr(routes,'fs',lambda:storage)
    response=await client.delete(f'/api/documents/{doc_id}')
    assert response.status_code==200
    assert database.__getitem__.return_value.delete_many.call_count==4
    storage.delete.assert_called_once_with(document['gridfs_id'])
    database.chat_history.delete_many.assert_called_once()

async def test_delete_processing_conflict(client,monkeypatch):
    database=MagicMock();doc_id=ObjectId()
    database.documents.find_one.return_value={'_id':doc_id,'status':'Processing'}
    database.documents.find_one_and_update.return_value=None
    monkeypatch.setattr(routes,'db',lambda:database)
    assert (await client.delete(f'/api/documents/{doc_id}')).status_code==409
    database.documents.delete_one.assert_not_called()

async def test_correct_field_recomputes_normalized_currency(client,monkeypatch):
    database=MagicMock();doc_id=ObjectId();field_id=ObjectId()
    database.documents.find_one.return_value={'_id':doc_id,'status':'Completed'}
    database.extracted_fields.find_one.return_value={'kind':'invoice_total'}
    database.extracted_fields.find_one_and_update.return_value={'_id':field_id,'value':'EUR 90.00'}
    monkeypatch.setattr(routes,'db',lambda:database)
    response=await client.patch(f'/api/documents/{doc_id}/fields/{field_id}',json={'value':'EUR 90.00'})
    assert response.status_code==200
    changes=database.extracted_fields.find_one_and_update.call_args.args[1]['$set']
    assert changes['normalized']==90 and changes['currency']=='EUR' and changes['corrected']
