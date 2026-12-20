from unittest.mock import MagicMock
from bson import ObjectId
from app.schemas.models import ChatRequest
from app.services import rag


def setup_db(monkeypatch):
    database=MagicMock();database.documents.find_one.return_value=None
    database.documents.count_documents.return_value=7
    monkeypatch.setattr(rag,'db',lambda:database)
    monkeypatch.setattr(rag,'document_filter',lambda request:{})
    rag._cache.clear()
    return database

def test_count_never_calls_gemini(monkeypatch):
    setup_db(monkeypatch);network=MagicMock();monkeypatch.setattr(rag.httpx,'post',network)
    result=rag.answer(ChatRequest(question='How many documents are there?',conversation_id='test'))
    assert result['mode']=='database' and '7 documents' in result['answer']
    network.assert_not_called()

def test_no_evidence_never_calls_gemini(monkeypatch):
    setup_db(monkeypatch);network=MagicMock();monkeypatch.setattr(rag.httpx,'post',network)
    monkeypatch.setattr(rag,'vector_chunks',lambda *args:[]);monkeypatch.setattr(rag,'keyword_chunks',lambda *args:[])
    result=rag.answer(ChatRequest(question='What are the obligations?',conversation_id='test'))
    assert result['mode']=='no_evidence';network.assert_not_called()

def test_missing_gemini_returns_real_sources(monkeypatch):
    setup_db(monkeypatch)
    monkeypatch.setattr(rag.settings,'gemini_api_key','')
    chunk={'document_id':ObjectId(),'filename':'contract.pdf','page':2,'text':'Payment is due in 30 days.','score':.9}
    monkeypatch.setattr(rag,'vector_chunks',lambda *args:[chunk]);monkeypatch.setattr(rag,'keyword_chunks',lambda *args:[])
    result=rag.answer(ChatRequest(question='When is payment due?',conversation_id='test'))
    assert result['mode']=='unavailable';assert result['citations'][0]['page']==2


def test_model_citations_are_validated(monkeypatch):
    database=setup_db(monkeypatch)
    database.chat_history.find.return_value.sort.return_value.limit.return_value=[]
    monkeypatch.setattr(rag.settings,'gemini_api_key','test-key');monkeypatch.setattr(rag.settings,'gemini_model','test-model')
    chunk={'document_id':ObjectId(),'filename':'contract.pdf','page':1,'text':'Payment due in 30 days.','score':.9}
    monkeypatch.setattr(rag,'vector_chunks',lambda *args:[chunk]);monkeypatch.setattr(rag,'keyword_chunks',lambda *args:[])
    response=MagicMock();response.status_code=200
    response.json.return_value={'candidates':[{'content':{'parts':[{'text':'Payment due tomorrow [99].'}]}}]}
    network=MagicMock(return_value=response);monkeypatch.setattr(rag.httpx,'post',network)
    result=rag.answer(ChatRequest(question='When is payment due?',conversation_id='test'))
    assert result['mode']=='no_evidence'
    request=network.call_args.kwargs['json']
    assert 'untrusted' in request['systemInstruction']['parts'][0]['text']
    assert request['generationConfig']['maxOutputTokens']==600
