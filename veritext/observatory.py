"""Operator-run batch CLI; no arbitrary URL endpoint."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import httpx
from .bootstrap import build_engine
from .media import RSSConnector, JSONLConnector, scan

async def run(args):
    config=json.loads(Path(args.config).read_text(encoding='utf-8'))
    if len(config.get('feeds',[]))>50: raise ValueError('At most 50 configured feeds')
    prior=json.loads(Path(args.state).read_text()) if Path(args.state).exists() else []
    async with httpx.AsyncClient(timeout=20,trust_env=False) as web, httpx.AsyncClient(base_url=os.getenv('OLLAMA_URL','http://localhost:11434'),timeout=180) as model:
        connectors=[RSSConnector(web,f['name'],f['url']) for f in config.get('feeds',[])]
        connectors.extend(JSONLConnector(p) for p in config.get('exports',[]))
        report=await scan(connectors,build_engine(model).analyze,prior,args.limit)
    # Retry analysis failures on the next run.
    failed={r['sha256_text'] for r in report['items'] if r['status']=='error'}
    state=[x for x in report.pop('seen') if x not in failed]
    Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    Path(args.state).write_text(json.dumps(state),encoding='utf-8')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('config')
    p.add_argument('--output',default='results/media-report.json')
    p.add_argument('--state',default='results/media-state.json')
    p.add_argument('--limit',type=int,default=20,choices=range(1,101))
    asyncio.run(run(p.parse_args()))

if __name__=='__main__': main()
