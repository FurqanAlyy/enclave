import asyncio
import logging
from contextlib import suppress
from app.services.guests import cleanup_loop
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError
from app.database import initialize, db
from app.routes.api import router
from app.routes.auth import router as auth_router
from app.utils.common import now

@asynccontextmanager
async def lifespan(app):
    try:
        initialize()
        # BackgroundTasks are in-process. Surface interrupted work for explicit retry.
        db().documents.update_many({'status':{'$in':['Pending','Processing']}},{'$set':{'status':'Failed','updated_at':now()}})
        db().processing_jobs.update_many({'status':{'$in':['Pending','Processing']}},{'$set':{'status':'Failed','error':'Processing interrupted by server restart. Reprocess the document.'}})
    except Exception:
        logging.warning('MongoDB unavailable at startup. Configure backend/.env and restart.')
    cleanup = asyncio.create_task(cleanup_loop(db))
    try:
        yield
    finally:
        cleanup.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup

app=FastAPI(title='Enclave API',version='1.0.0',lifespan=lifespan,description='Private document processing workspaces.')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_methods=['*'],allow_headers=['*'])

@app.exception_handler(HTTPException)
async def http_error(request:Request,exc:HTTPException):
    return JSONResponse(status_code=exc.status_code,content={'error':{'message':exc.detail}})
@app.exception_handler(RequestValidationError)
async def validation_error(request:Request,exc:RequestValidationError):
    return JSONResponse(status_code=422,content={'error':{'message':'Invalid request','details':[{'field':'.'.join(map(str,e['loc'])),'message':e['msg']} for e in exc.errors()]}})
@app.exception_handler(PyMongoError)
async def database_error(request:Request,exc:PyMongoError):
    logging.error('MongoDB operation failed: %s',type(exc).__name__)
    return JSONResponse(status_code=503,content={'error':{'message':'MongoDB unavailable. Check connection, network access and indexes.'}})
@app.exception_handler(Exception)
async def unexpected_error(request:Request,exc:Exception):
    logging.exception('Unexpected request error')
    return JSONResponse(status_code=500,content={'error':{'message':'Unexpected server error. Check backend logs.'}})
@app.middleware('http')
async def browser_protection(request, call_next):
    if request.url.path.startswith('/api/'):
        if request.method in {'POST','PUT','PATCH','DELETE'} and '1' not in (request.headers.get('X-Enclave-Request'), request.headers.get('X-DocuVault-Request')):
            return JSONResponse(status_code=403, content={'error':{'message':'Missing application request header.'}})
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        return response
    return await call_next(request)

app.include_router(auth_router)
app.include_router(router)
