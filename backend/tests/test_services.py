from io import BytesIO
from unittest.mock import MagicMock
import pytest
from PIL import Image
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError
from bson import ObjectId
from app.services.classifier import classify
from app.services.field_extractor import extract_fields, normalize
from app.services.duplicate import file_hash
from app.services.ingestion import validate_file, ingest
from app.services.embeddings import chunk_text
from app.services.rag import bounded_context
from app.services.search import document_filter, search, vector_chunks
from app.schemas.models import Filters, SearchRequest


def png():
    stream=BytesIO();Image.new('RGB',(20,20),'white').save(stream,format='PNG');return stream.getvalue()

@pytest.mark.parametrize('filename,data,code',[
    ('bad.exe',b'content',415),('empty.pdf',b'',422),('fake.pdf',b'no PDF',415),
    ('bad.jpg',b'not an image',415),('wrong.jpg',png(),415)])
def test_file_validation_rejects(filename,data,code):
    with pytest.raises(HTTPException) as e: validate_file(filename,data)
    assert e.value.status_code==code

def test_valid_image_and_size_limit(monkeypatch):
    from app.services import ingestion
    assert validate_file('image.png',png())=='image/png'
    monkeypatch.setattr(ingestion.settings,'max_file_size_mb',1)
    with pytest.raises(HTTPException) as e: validate_file('large.pdf',b'%PDF-'+b' '*1048576)
    assert e.value.status_code==413

def test_duplicate_is_not_stored_or_queued(monkeypatch):
    from app.services import ingestion
    database=MagicMock();storage=MagicMock();existing={'_id':ObjectId(),'filename':'existing.pdf'}
    database.documents.insert_one.side_effect=DuplicateKeyError('duplicate hash')
    database.documents.find_one_and_update.return_value=existing
    monkeypatch.setattr(ingestion,'db',lambda:database);monkeypatch.setattr(ingestion,'fs',lambda:storage)
    result=ingest('same.pdf',b'%PDF-sample')
    assert result['duplicate'] is True
    assert result['document']['id']==str(existing['_id'])
    storage.put.assert_not_called()
    database.processing_jobs.insert_one.assert_not_called()
    assert file_hash(b'a')==file_hash(b'a')!=file_hash(b'b')

def test_ingestion_rolls_back_gridfs_failure(monkeypatch):
    from app.services import ingestion
    database=MagicMock();storage=MagicMock();storage.put.side_effect=RuntimeError('storage unavailable')
    monkeypatch.setattr(ingestion,'db',lambda:database);monkeypatch.setattr(ingestion,'fs',lambda:storage)
    with pytest.raises(RuntimeError):ingest('file.pdf',b'%PDF-data')
    database.documents.delete_one.assert_called_once()

@pytest.mark.parametrize('text,category',[
    ('INVOICE\nBill to: Example Ltd\nAmount due: USD 250','Invoice'),
    ('Resume\nExperience\nSkills\nEducation','Resume / CV'),
    ('This agreement binds the parties until termination.','Contract / Legal Document'),
    ('Bank statement\nOpening balance\nClosing balance','Bank Statement'),
    ('Patient diagnosis medical laboratory','Medical Report'),
    ('University academic transcript semester grade','Academic Document'),
    ('Receipt cashier paid cash','Receipt'),
    ('Report executive summary methodology findings','General Report'),
    ('A quiet afternoon in a park','Other'),
    ('invoice receipt','Other')])
def test_classification(text,category):
    result=classify(text);assert result['category']==category;assert 0<=result['confidence']<=1

def test_fields_preserve_evidence_and_normalize():
    text='Invoice #: INV-2026-09\nDate: 2026-12-01\nEmail: hello@example.test\nPhone: +1 202-555-0142\nTotal: USD 1,250.50\nAddress: 14 Demo Lane, Example City'
    fields=extract_fields(text,3,use_spacy=False)
    kinds={f['kind']:f for f in fields}
    assert kinds['invoice_number']['value']=='INV-2026-09'
    assert kinds['invoice_total']['normalized']==1250.5
    assert kinds['invoice_total']['currency']=='USD'
    assert kinds['date']['normalized']=='2026-12-01'
    assert all(f['page']==3 and f['value'] in f['supporting_text'] for f in fields)
    assert extract_fields('Nothing to extract here.',1,use_spacy=False)==[]
    with pytest.raises(ValueError):normalize('date','2026-99-40')

class Tokenizer:
    model_max_length=256
    def encode(self,text,add_special_tokens=False):return text.split()
    def decode(self,tokens,skip_special_tokens=True):return ' '.join(tokens)

def test_chunking_bounds_overlap_and_coverage():
    source=[f'word{i}' for i in range(603)]
    chunks=list(chunk_text(' '.join(source),Tokenizer()))
    assert all(len(c.split())<=200 for c in chunks)
    assert chunks[0].split()[-30:]==chunks[1].split()[:30]
    assert chunks[-1].split()[-1]=='word602'
    assert len(set(' '.join(chunks).split()))==603
    assert list(chunk_text('  ',Tokenizer()))==[]

def test_context_budget_unicode_and_sources():
    chunks=[{'document_id':ObjectId(),'filename':f'file-{i}.pdf','page':i+1,'text':'\\"こんにちは🙂'*500} for i in range(6)]
    context,citations=bounded_context(chunks,2000)
    assert len(context.encode('utf-8'))<=2000
    assert 3<=len(citations)<=5
    assert [c['number'] for c in citations]==list(range(1,len(citations)+1))
    assert all(c['page']>=1 for c in citations)
    assert bounded_context([],100)==('',[])

def test_metadata_combines_constraints_and_escapes_regex(monkeypatch):
    from app.services import search as service
    database=MagicMock();ids=[ObjectId()];database.extracted_fields.distinct.return_value=ids
    monkeypatch.setattr(service,'db',lambda:database)
    result=document_filter(Filters(category='Invoice',name='a.*',reference='INV',amount_min=10,amount_max=50,date_from='2026-01-01',document_ids=[str(ids[0])]))
    assert result['category']=='Invoice';assert len(result['$and'])==4
    assert database.extracted_fields.distinct.call_args_list[0].args[1]['normalized']=={'$regex':r'a\.\*'}
    assert result['_id']['$in']==ids

def test_keyword_query_pagination(monkeypatch):
    from app.services import search as service
    database=MagicMock();cursor=database.documents.find.return_value
    cursor.sort.return_value=cursor;cursor.skip.return_value=cursor;cursor.limit.return_value=[{'_id':ObjectId(),'text':'Payment terms net 30','filename':'invoice.pdf'}]
    database.documents.count_documents.return_value=13
    monkeypatch.setattr(service,'db',lambda:database)
    result=search(SearchRequest(query='payment',page=2,page_size=12))
    assert result['total']==13;assert 'Payment' in result['items'][0]['snippet']
    cursor.skip.assert_called_once_with(12)
    assert database.documents.find.call_args.args[0]['$text']=={'$search':'payment'}

def test_vector_scope_and_dimensions(monkeypatch):
    from app.services import search as service
    database=MagicMock();doc_id=ObjectId();database.documents.distinct.return_value=[doc_id]
    database.document_chunks.aggregate.return_value=[]
    monkeypatch.setattr(service,'db',lambda:database);monkeypatch.setattr(service,'embed',lambda _: [[0.1]*384])
    vector_chunks('payment terms',Filters(document_ids=[str(doc_id)]))
    stage=database.document_chunks.aggregate.call_args.args[0][0]['$vectorSearch']
    assert stage['filter']=={'document_id':{'$in':[doc_id]}}
    assert len(stage['queryVector'])==384


def test_digital_and_mixed_pdf_extraction(monkeypatch):
    fitz=pytest.importorskip('fitz',reason='PyMuPDF not installed')
    from app.services import pdf_extractor
    doc=fitz.open();page=doc.new_page();page.insert_text((40,50),'INVOICE number INV-99. This digital page contains enough text to avoid OCR.')
    doc.new_page()
    monkeypatch.setattr(pdf_extractor,'extract_image',lambda _: 'Scanned page text')
    pages=list(pdf_extractor.extract_pages(doc.tobytes(),'application/pdf'))
    assert [p['method'] for p in pages]==['digital','ocr']
    assert [p['page'] for p in pages]==[1,2]
    assert 'INV-99' in pages[0]['text'];assert pages[1]['text']=='Scanned page text'
