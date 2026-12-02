"""Offline evaluation; abstentions and errors are never silently dropped."""
import argparse
import asyncio
import hashlib
import json
import os
from collections import Counter, defaultdict
from pathlib import Path
from pydantic import BaseModel, Field
from typing import Literal
from .domain import Request

class Example(BaseModel):
    id: str = Field(min_length=1)
    text: str = Field(min_length=30,max_length=30000)
    label: Literal['human','ai','hybrid']
    language: str
    genre: str
    group: str
    context: str = Field(default='',max_length=6000)

def load_dataset(path):
    rows = [Example.model_validate_json(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]
    if not rows: raise ValueError('Empty evaluation set')
    if len({r.id for r in rows}) != len(rows): raise ValueError('Duplicate IDs')
    if len({r.text.strip() for r in rows}) != len(rows): raise ValueError('Duplicate texts')
    return rows

def divide(n,d): return n/d if d else None

def summarize(rows):
    counts=Counter((r['label'],r['prediction']) for r in rows)
    n=len(rows)
    human=sum(v for (l,p),v in counts.items() if l=='human')
    ai=sum(v for (l,p),v in counts.items() if l=='ai')
    hybrid=sum(v for (l,p),v in counts.items() if l=='hybrid')
    flagged=sum(v for (l,p),v in counts.items() if p=='flagged')
    errors=sum(v for (l,p),v in counts.items() if p=='error')
    abstained=sum(v for (l,p),v in counts.items() if p=='abstain')
    return {'n':n,'human_n':human,'ai_n':ai,'hybrid_n':hybrid,
            'human_false_positive_rate':divide(counts['human','flagged'],human),
            'ai_flag_rate':divide(counts['ai','flagged'],ai),
            'hybrid_flag_rate':divide(counts['hybrid','flagged'],hybrid),
            'flag_precision':divide(counts['ai','flagged']+counts['hybrid','flagged'],flagged),
            'flag_rate':divide(flagged,n),'abstention_rate':divide(abstained,n),
            'error_rate':divide(errors,n),
            'outcomes':{l:{p:counts[l,p] for p in ('flagged','abstain','error')} for l in ('human','ai','hybrid')}}

async def evaluate(examples, analyze, timeout=600):
    rows=[]
    for example in examples:
        try:
            result=await asyncio.wait_for(analyze(Request(text=example.text,context=example.context)),timeout)
            assessment=result['report']['assessment']
            prediction={'indicios de asistencia IA':'flagged','indicios ambiguos':'abstain','insuficiente':'abstain'}[assessment]
        except Exception:
            prediction='error'
        rows.append({'id':example.id,'label':example.label,'language':example.language,'genre':example.genre,'prediction':prediction})
    slices={}
    for key in ('language','genre'):
        grouped=defaultdict(list)
        for row in rows: grouped[row[key]].append(row)
        slices[key]={k:summarize(v) for k,v in sorted(grouped.items())}
    return {'overall':summarize(rows),'slices':slices,'rows':rows}

async def run(args):
    import httpx
    from .bootstrap import build_engine
    examples=load_dataset(args.dataset)
    async with httpx.AsyncClient(base_url=os.getenv('OLLAMA_URL','http://localhost:11434'),timeout=180) as client:
        report=await evaluate(examples,build_engine(client).analyze,args.timeout)
    report['dataset_sha256']=hashlib.sha256(Path(args.dataset).read_bytes()).hexdigest()
    report['model']=os.getenv('OLLAMA_MODEL','qwen2.5:7b')
    report['policy']='Only explicit AI-assistance indications count as flags; ambiguous and insufficient are abstentions. Hybrid counts as AI-assisted for flag precision.'
    Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset')
    parser.add_argument('--output',default='benchmark-report.json')
    parser.add_argument('--timeout',type=float,default=600)
    args=parser.parse_args()
    if args.timeout<=0: parser.error('timeout must be positive')
    asyncio.run(run(args))

if __name__=='__main__': main()
