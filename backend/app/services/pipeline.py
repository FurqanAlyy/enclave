import logging
from threading import Semaphore
from app.database import db, fs
from app.utils.common import now
from app.services.pdf_extractor import extract_pages
from app.services.classifier import classify
from app.services.field_extractor import extract_fields
from app.services.embeddings import chunk_text, embed

worker = Semaphore(1)
def process(document_id):
    with worker:
        d=db()
        doc=d.documents.find_one_and_update({'_id':document_id,'status':'Pending'}, {'$set':{'status':'Processing','updated_at':now()}})
        if not doc: return
        def progress(status, percent, **extra):
            d.processing_jobs.update_one({'document_id':document_id}, {'$set':{'status':status,'progress':percent,'updated_at':now(),**extra}},upsert=True)
            d.documents.update_one({'_id':document_id},{'$set':{'status':status,'updated_at':now()}})
        try:
            progress('Processing',5,error=None)
            for collection in ('document_pages','extracted_fields','document_chunks'):
                d[collection].delete_many({'document_id':document_id})
            texts=[]; warnings=[]; count=0
            data=fs().get(doc['gridfs_id']).read()
            for page in extract_pages(data,doc['mime_type']):
                count+=1; page['document_id']=document_id
                d.document_pages.insert_one(page); texts.append(page['text'])
                try: fields=extract_fields(page['text'],page['page'])
                except (OSError, ImportError):
                    fields=extract_fields(page['text'],page['page'],False)
                    warnings.append('spaCy en_core_web_sm unavailable; regex extraction completed. Install model and reprocess for names.')
                if fields: d.extracted_fields.insert_many([{'document_id':document_id,**f} for f in fields])
                progress('Processing',min(65,10+count*2))
            text='\n'.join(texts)
            prediction=classify(text)
            d.documents.update_one({'_id':document_id},{'$set':{**prediction,'text':text.encode('utf-8')[:8000000].decode('utf-8', errors='ignore'),'page_count':count}})
            progress('Processing',70)
            indexed=True
            try:
                for page in d.document_pages.find({'document_id':document_id}):
                    chunks=list(chunk_text(page['text']))
                    for start in range(0,len(chunks),32):
                        batch=chunks[start:start+32]; vectors=embed(batch)
                        if batch: d.document_chunks.insert_many([{'document_id':document_id,'filename':doc['filename'],'page':page['page'],'text':t,'embedding':v} for t,v in zip(batch,vectors)])
            except Exception:
                logging.exception('Embedding generation failed')
                indexed=False
                d.document_chunks.delete_many({'document_id':document_id})
                warnings.append('Semantic indexing unavailable. Check local embedding model installation and reprocess. Keyword search remains available.')
            if not text.strip(): warnings.append('No readable text found in this document.')
            d.documents.update_one({'_id':document_id},{'$set':{'semantic_indexed':indexed,'warnings':sorted(set(warnings))}})
            progress('Completed',100)
        except Exception as exc:
            logging.exception('Document processing failed')
            progress('Failed',0,error=f'{type(exc).__name__}: Processing failed. Check PDF, OCR installation and backend logs; then reprocess.')
