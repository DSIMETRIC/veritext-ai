import os
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, HTTPException, Request as HTTPRequest
from fastapi.responses import FileResponse
from veritext.domain import Request
from veritext.bootstrap import build_engine
from veritext.ports import ModelError
from veritext.tools import metrics

@asynccontextmanager
async def lifespan(app):
    async with httpx.AsyncClient(base_url=os.getenv('OLLAMA_URL','http://ollama:11434'),timeout=180) as client:
        app.state.engine = build_engine(client)
        yield

app = FastAPI(title='VeriText AI', version='0.4.0-dev', lifespan=lifespan)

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
