import re
from fastapi import HTTPException
from app.database import db
from app.utils.common import oid, public
from app.services.embeddings import embed
from app.config import settings

def document_filter(filters):
    d=db(); query={"owner":filters._owner}; clauses=[]
    if filters.category: query['category']=filters.category
    if filters.document_ids is not None: query['_id']={'$in':[oid(x) for x in filters.document_ids]}
    def field_match(kind, condition):
        ids=d.extracted_fields.distinct('document_id',{'kind':{'$in':kind},'normalized':condition})
        clauses.append({'_id':{'$in':ids}})
    if filters.name: field_match(['person','organization'],{'$regex':re.escape(filters.name.casefold())})
    if filters.reference: field_match(['reference_number','invoice_number'],{'$regex':re.escape(filters.reference.casefold())})
    if filters.date_from or filters.date_to:
        cond={}
        if filters.date_from: cond['$gte']=filters.date_from.isoformat()
        if filters.date_to: cond['$lte']=filters.date_to.isoformat()
        field_match(['date'],cond)
    if filters.amount_min is not None or filters.amount_max is not None:
        cond={}
        if filters.amount_min is not None: cond['$gte']=filters.amount_min
        if filters.amount_max is not None: cond['$lte']=filters.amount_max
        field_match(['amount','invoice_total'],cond)
    if clauses: query['$and']=clauses
    return query

def snippet(text, query):
    words=re.findall(r'\w+',query)
    position=next((text.lower().find(w.lower()) for w in words if w.lower() in text.lower()),0)
    start=max(0,position-80)
    return ('…' if start else '')+text[start:start+350]+('…' if len(text)>start+350 else '')

def vector_chunks(question, filters, limit=5):
    match=document_filter(filters); match['status']='Completed'
    ids=db().documents.distinct('_id',match)
    if not ids: return []
    try:
        return list(db().document_chunks.aggregate([{'$vectorSearch':{
            'index':settings.vector_index_name,'path':'embedding','queryVector':embed([question])[0],
            'numCandidates':max(100,limit*20),'limit':limit,'filter':{'document_id':{'$in':ids}}}},
            {'$project':{'embedding':0}}, {'$set':{'score':{'$meta':'vectorSearchScore'}}}]))
    except Exception as exc:
        raise HTTPException(503,'Semantic search unavailable. Check the local embedding model and Atlas vector index.') from exc

def keyword_chunks(question, filters, limit=5):
    match=document_filter(filters); match['$text']={'$search':question}; match['status']='Completed'
    docs=list(db().documents.find(match,{'text':1,'filename':1,'score':{'$meta':'textScore'}}).sort([('score',{'$meta':'textScore'})]).limit(limit))
    results=[]
    terms=set(re.findall(r'\w+',question.lower()))
    for doc in docs:
        pages=list(db().document_pages.find({'document_id':doc['_id']}))
        pages.sort(key=lambda p:sum(p['text'].lower().count(t) for t in terms),reverse=True)
        for page in pages[:2]:
            results.append({'_id':f"{doc['_id']}:{page['page']}",'document_id':doc['_id'],'filename':doc['filename'],'page':page['page'],'text':snippet(page['text'],question),'score':1})
    return results[:limit]

def search(request, sort='default', page_evidence=False):
    d=db(); offset=(request.page-1)*request.page_size
    if request.mode=='semantic':
        if not request.query.strip(): raise HTTPException(422,'Enter a semantic search question')
        # Atlas returns a bounded ranked result set; paginate that set explicitly.
        chunks=vector_chunks(request.query,request,100)
        unique={}
        for c in chunks:
            key=str(c['document_id'])
            if key not in unique:
                doc=d.documents.find_one({'_id':c['document_id'], 'owner':request._owner},{'text':0})
                if doc: unique[key]={**doc,'snippet':c['text'],'page':c['page'],'score':c['score']}
        results=list(unique.values())
        return {'items':public(results[offset:offset+request.page_size]),'total':len(results),'bounded':True}
    query=document_filter(request)
    if request.query.strip(): query['$text']={'$search':request.query}
    projection={'score':{'$meta':'textScore'}} if request.query.strip() else None
    cursor=d.documents.find(query,projection)
    ordering = {'newest':('created_at',-1),'oldest':('created_at',1),'name':('filename',1),'size':('size',-1)}
    if sort in ordering:
        cursor=cursor.sort([ordering[sort],('_id',1)])
    else:
        cursor=cursor.sort([('score',{'$meta':'textScore'})]) if request.query.strip() else cursor.sort('created_at',-1)
    results=[]
    for doc in cursor.skip(offset).limit(request.page_size):
        doc['snippet']=snippet(doc.pop('text',''),request.query)
        if page_evidence and request.query.strip():
            terms=re.findall(r'\w+',request.query.lower())
            best_score=0
            for page in d.document_pages.find({'document_id':doc['_id']},{'page':1,'text':1}):
                score=sum(page['text'].lower().count(term) for term in terms)
                if score>best_score:
                    best_score=score
                    doc.update(page=page['page'],snippet=snippet(page['text'],request.query))
        results.append(doc)
    return {'items':public(results),'total':d.documents.count_documents(query),'bounded':False}
