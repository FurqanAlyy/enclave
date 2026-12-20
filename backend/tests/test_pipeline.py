from unittest.mock import MagicMock
from bson import ObjectId
from app.services import pipeline


def test_pipeline_retains_text_when_embeddings_fail(monkeypatch):
    database=MagicMock();storage=MagicMock();doc_id=ObjectId()
    database.documents.find_one_and_update.return_value={'_id':doc_id,'filename':'invoice.pdf','gridfs_id':ObjectId(),'mime_type':'application/pdf'}
    storage.get.return_value.read.return_value=b'%PDF-test'
    page={'page':1,'text':'Invoice number INV-10. Amount due USD 100.00','method':'digital'}
    database.document_pages.find.return_value=[page]
    monkeypatch.setattr(pipeline,'db',lambda:database);monkeypatch.setattr(pipeline,'fs',lambda:storage)
    monkeypatch.setattr(pipeline,'extract_pages',lambda *args:iter([dict(page)]))
    monkeypatch.setattr(pipeline,'extract_fields',lambda *args:[])
    monkeypatch.setattr(pipeline,'chunk_text',MagicMock(side_effect=RuntimeError('model missing')))
    pipeline.process(doc_id)
    updates=[call.args[1]['$set'] for call in database.documents.update_one.call_args_list]
    assert any(u.get('text')==page['text'] for u in updates)
    assert any(u.get('semantic_indexed') is False and u.get('warnings') for u in updates)
    assert updates[-1]['status']=='Completed'
    database.document_chunks.delete_many.assert_called_once()


def test_pipeline_failure_marks_job_retryable(monkeypatch):
    database=MagicMock();storage=MagicMock();doc_id=ObjectId()
    database.documents.find_one_and_update.return_value={'_id':doc_id,'filename':'bad.pdf','gridfs_id':ObjectId(),'mime_type':'application/pdf'}
    storage.get.side_effect=ValueError('bad file')
    monkeypatch.setattr(pipeline,'db',lambda:database);monkeypatch.setattr(pipeline,'fs',lambda:storage)
    pipeline.process(doc_id)
    update=database.processing_jobs.update_one.call_args.args[1]['$set']
    assert update['status']=='Failed' and 'reprocess' in update['error']
