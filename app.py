import os
import asyncio
from typing import Literal
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, Request as HTTPRequest
from fastapi.responses import FileResponse
from veritext.domain import Request, DocumentRequest
from veritext.documents import DocumentRegistry, DocumentError, MAX_BYTES
from veritext.bootstrap import build_engine
from veritext.ports import ModelError
from veritext.tools import metrics

@asynccontextmanager
async def lifespan(app):
    async with httpx.AsyncClient(base_url=os.getenv('OLLAMA_URL','http://ollama:11434'),timeout=180) as client:
        app.state.engine = build_engine(client)
        yield

app = FastAPI(title='VeriText AI', version='0.7.0-dev', lifespan=lifespan)

@app.get('/')
def home(): return FileResponse('index.html')

@app.get('/health')
def health(): return {'status':'ok'}

@app.post('/analyze')
async def analyze(req:Request, http_request:HTTPRequest):
    try:
        return await http_request.app.state.engine.analyze(req)
    except ModelError as exc:
        raise HTTPException(503,'No se pudo completar el análisis local. Comprueba Ollama y el modelo.') from exc


@app.post('/analyze/document')
async def analyze_document(http_request: HTTPRequest, format: Literal['pdf','docx']):
    data = bytearray()
    async for chunk in http_request.stream():
        if len(data)+len(chunk)>MAX_BYTES:
            raise HTTPException(413,'File exceeds 5 MiB')
        data.extend(chunk)
    try:
        doc = await asyncio.to_thread(DocumentRegistry().extract,format,bytes(data))
    except DocumentError as exc:
        raise HTTPException(422,str(exc)) from exc
    if len(doc.text)<30:
        return {'document':doc.facts,'report':{'assessment':'insuficiente','evidence':[],
            'limitations':['No hay suficiente texto extraído; OCR no disponible.'],
            'summary':'No hay evidencia suficiente.'},'metrics':metrics(doc.text),'tools_used':[],'agents_used':[]}
    result=await analyze(DocumentRequest(text=doc.text,document=doc.facts),http_request)
    return {**result,'document':doc.facts}
