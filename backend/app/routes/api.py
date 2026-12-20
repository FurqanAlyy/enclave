import csv
import io
import json
import re
from urllib.parse import quote
from typing import Literal
from fastapi import APIRouter, BackgroundTasks, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse, Response
from pymongo import ReturnDocument
from app.database import db, fs
from app.config import settings
from app.schemas.models import SearchRequest, ChatRequest, FieldUpdate, CATEGORIES
from app.services.ingestion import ingest
from app.services.pipeline import process
from app.services.search import search
from app.services.rag import answer, _cache
from app.services.field_extractor import normalize, currency
from app.utils.common import oid, public, now

from app.services.guests import file_lock, is_guest
from contextlib import nullcontext
from app.routes.auth import User

router=APIRouter(prefix='/api')
def get_document(document_id, user):
    doc=db().documents.find_one({'_id':oid(document_id),'owner':user},{'text':0})
    if not doc: raise HTTPException(404,'Document not found')
    return doc

@router.get('/health')
def health():
    connected=False
    try: db().command('ping');connected=True
    except Exception: pass
    return {'status':'ok' if connected else 'degraded','database':connected,'gemini_configured':bool(settings.gemini_api_key and settings.gemini_model)}

@router.get('/categories')
def categories(): return {'items':CATEGORIES}

@router.post('/documents/upload',status_code=201)
def upload(user:User,background_tasks:BackgroundTasks, files:list[UploadFile]=File(...)):
    if len(files)>30: raise HTTPException(422,'Upload at most 30 files per batch')
    results=[]
    for file in files:
        try:
            data=file.file.read(settings.max_file_size_mb*1024*1024+1)
            result=ingest(file.filename or 'unnamed',data,user)
            results.append(result)
            if not result['duplicate']: background_tasks.add_task(process,oid(result['document']['id']))
        except HTTPException as exc:
            results.append({'filename':file.filename,'error':exc.detail,'status_code':exc.status_code})
        finally: file.file.close()
    return {'items':results}

@router.get('/documents')
def documents(user:User,q:str=Query('',max_length=1000),category:str|None=None,page:int=Query(1,ge=1,le=10000),page_size:int=Query(12,ge=1,le=100),sort:Literal['default','newest','oldest','name','size']='default'):
    if category and category not in CATEGORIES: raise HTTPException(422, 'Unknown category')
    request=SearchRequest(query=q,category=category,page=page,page_size=page_size)
    request._owner=user
    return search(request, sort=sort)

@router.get('/document-options')
def document_options(user:User, q:str=Query('',max_length=200), page:int=Query(1,ge=1),
                     document_id:str|None=None):
    match={'owner':user}
    if q.strip(): match['filename']={'$regex':re.escape(q.strip()),'$options':'i'}
    if document_id: match['_id']=oid(document_id)
    documents=db().documents
    rows=documents.find(match,{'filename':1}).sort([('created_at',-1),('_id',1)]).skip((page-1)*12).limit(12)
    return {'items':public(list(rows)),'total':documents.count_documents(match)}


@router.post('/search')
def search_api(request:SearchRequest,user:User):
    request._owner=user
    return search(request, page_evidence=True)

@router.get('/stats')
def stats(user:User):
    d=db(); statuses={r['_id']:r['count'] for r in d.documents.aggregate([{'$match':{'owner':user}},{'$group':{'_id':'$status','count':{'$sum':1}}}])}
    cats=list(d.documents.aggregate([{'$match':{'owner':user}},{'$group':{'_id':'$category','count':{'$sum':1}}},{'$sort':{'count':-1}}]))
    duplicates=list(d.documents.aggregate([{'$match':{'owner':user}},{'$group':{'_id':None,'count':{'$sum':'$duplicate_count'},'bytes':{'$sum':'$size'}}}]))
    return {'total':sum(statuses.values()),'statuses':statuses,'duplicates':duplicates[0]['count'] if duplicates else 0,
            'storage_bytes':duplicates[0]['bytes'] if duplicates else 0,
            'activity':public(list(d.documents.find({'owner':user},{'filename':1,'status':1,'updated_at':1}).sort('updated_at',-1).limit(5))),
            'categories':[{'category':c['_id'],'count':c['count']} for c in cats],
            'recent':public(list(d.documents.find({'owner':user},{'text':0}).sort('created_at',-1).limit(6)))}

@router.get('/documents/{document_id}')
def details(document_id:str,user:User):
    doc=get_document(document_id,user); key={'document_id':doc['_id']}
    return {'document':public(doc),'pages':public(list(db().document_pages.find(key).sort('page',1))),
            'fields':public(list(db().extracted_fields.find(key).sort('page',1))),
            'job':public(db().processing_jobs.find_one(key))}

@router.get('/documents/{document_id}/status')
def status(document_id:str,user:User):
    doc=get_document(document_id,user)
    return public(db().processing_jobs.find_one({'document_id':doc['_id']}))

@router.get('/documents/{document_id}/download')
def download(document_id:str,user:User,inline:bool=False):
    doc=get_document(document_id,user)
    if not doc.get('gridfs_id'): raise HTTPException(409,'File storage is not ready')
    stream=fs().get(doc['gridfs_id'])
    def content():
        try:
            while chunk:=stream.read(256*1024): yield chunk
        finally: stream.close()
    disposition='inline' if inline else 'attachment'
    return StreamingResponse(content(),media_type=doc['mime_type'],headers={'Content-Disposition':f"{disposition}; filename*=UTF-8''{quote(doc['filename'])}",'X-Content-Type-Options':'nosniff'})

@router.get('/documents/{document_id}/pages/{page}/preview')
def page_preview(document_id:str, page:int, user:User, thumbnail:bool=False, field_id:str|None=None):
    import pymupdf
    document = get_document(document_id, user)
    if page < 1 or not document.get('gridfs_id'):
        raise HTTPException(404, 'Page unavailable')
    if document['mime_type'] != 'application/pdf':
        if page != 1: raise HTTPException(404, 'Page unavailable')
        return download(document_id,user,inline=True)
    stream = fs().get(document['gridfs_id'])
    try:
        content = stream.read()
    finally:
        stream.close()
    try:
        pdf = pymupdf.open(stream=content,filetype='pdf')
    except (RuntimeError,ValueError):
        raise HTTPException(422,'PDF preview unavailable')
    with pdf:
        if pdf.needs_pass or page > len(pdf): raise HTTPException(404,'Page unavailable')
        original = pdf[page-1]
        if field_id and not thumbnail:
            field = db().extracted_fields.find_one({'document_id':document['_id'],'_id':oid(field_id),'page':page})
            if field:
                matches = original.search_for(field.get('supporting_text') or field['value'])
                if len(matches)==1:
                    original.add_highlight_annot(matches[0])
        scale = min(2.5,(160 if thumbnail else 1800)/max(original.rect.width,original.rect.height,1))
        pixels = original.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False)
        return Response(pixels.tobytes('png'),media_type='image/png')


@router.delete('/documents/{document_id}')
def delete(document_id:str,user:User):
    doc=get_document(document_id,user)
    locked=db().documents.find_one_and_update({'_id':doc['_id'],'status':{'$in':['Completed','Failed','Deleting']}},{'$set':{'status':'Deleting'}})
    if not locked: raise HTTPException(409,'Wait until document processing finishes before deleting')
    for collection in ('document_pages','extracted_fields','document_chunks','processing_jobs'):
        db()[collection].delete_many({'document_id':doc['_id']})
    db().chat_history.delete_many({'owner':user,'citations.document_id':document_id})
    if doc.get('gridfs_id'): fs().delete(doc['gridfs_id'])
    db().documents.delete_one({'_id':doc['_id']});_cache.clear()
    return {'deleted':True}

@router.post('/documents/{document_id}/reprocess',status_code=202)
def reprocess(document_id:str,user:User,background_tasks:BackgroundTasks):
    with file_lock if is_guest(user) else nullcontext():
        doc=get_document(document_id,user)
        result=db().documents.update_one({'_id':doc['_id'],'status':{'$in':['Completed','Failed']}},{'$set':{'status':'Pending','updated_at':now()}})
        if not result.modified_count: raise HTTPException(409,'Document is already queued or processing')
        db().processing_jobs.update_one({'document_id':doc['_id']},{'$set':{'status':'Pending','progress':0,'error':None}},upsert=True)
        _cache.clear();background_tasks.add_task(process,doc['_id'])
        return {'status':'Pending'}

@router.patch('/documents/{document_id}/fields/{field_id}')
def correct(document_id:str,field_id:str,request:FieldUpdate,user:User):
    doc=get_document(document_id,user)
    if doc['status']!='Completed': raise HTTPException(409,'Wait until processing completes')
    key={'_id':oid(field_id),'document_id':doc['_id']};field=db().extracted_fields.find_one(key)
    if not field: raise HTTPException(404,'Field not found')
    try: normalized=normalize(field['kind'],request.value)
    except ValueError as exc: raise HTTPException(422,str(exc))
    updates={'value':request.value,'normalized':normalized,'confidence':1.0,'corrected':True,'updated_at':now()}
    if field['kind'] in {'amount','invoice_total'}: updates['currency']=currency(request.value)
    updated=db().extracted_fields.find_one_and_update(key,{'$set':updates},return_document=ReturnDocument.AFTER)
    db().documents.update_one({'_id':doc['_id']},{'$set':{'updated_at':now()}});_cache.clear()
    return public(updated)

@router.get('/documents/{document_id}/export')
def export(document_id:str,user:User,format:str=Query('json',pattern='^(json|csv)$')):
    data=details(document_id,user)
    if format=='json': return Response(json.dumps(data,indent=2),media_type='application/json',headers={'Content-Disposition':'attachment; filename="document.json"'})
    stream=io.StringIO();writer=csv.writer(stream);writer.writerow(['kind','value','page','confidence','supporting_text'])
    for f in data['fields']:
        row=[f[k] for k in ('kind','value','page','confidence','supporting_text')]
        writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for v in row])
    return Response(stream.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename="fields.csv"'})

@router.post('/chat')
def chat(request:ChatRequest,user:User):
    request._owner=user
    return answer(request)

@router.get('/conversations')
def conversations(user:User,page:int=Query(1,ge=1,le=10000)):
    if is_guest(user): return {'items':[]}
    rows=db().chat_history.aggregate([
        {'$match':{'owner':user}},
        {'$project':{'conversation_id':1,'question':1,'created_at':1}},
        {'$sort':{'created_at':1,'_id':1}},
        {'$group':{'_id':'$conversation_id','question':{'$first':'$question'},'updated_at':{'$last':'$created_at'}}},
        {'$sort':{'updated_at':-1,'_id':1}},{'$skip':(page-1)*50},{'$limit':51}
    ])
    threads=list(rows)
    return {'items':public(threads[:50]),'has_more':len(threads)>50}

@router.get('/chat/{conversation_id}')
def history(conversation_id:str,user:User):
    if is_guest(user): return {'items':[]}
    rows=list(db().chat_history.find({'owner':user,'conversation_id':conversation_id}).sort('created_at',-1).limit(50))
    return {'items':public(list(reversed(rows)))}
