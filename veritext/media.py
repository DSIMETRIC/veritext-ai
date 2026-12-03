"""Opt-in media ingestion. Network destinations are operator-configured, never LLM-selected."""
import asyncio
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit
from defusedxml.ElementTree import fromstring
from html.parser import HTMLParser
from .domain import Request

MAX_FEED=1024*1024
MAX_ITEMS=20

class MediaError(ValueError): pass

@dataclass(frozen=True)
class Content:
    source: str
    url: str
    title: str
    text: str
    kind: str='rss'
    published: str=''

class Connector(Protocol):
    async def collect(self) -> list[Content]: ...

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.hidden+=1
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.hidden: self.hidden-=1
    def handle_data(self,data):
        if not self.hidden: self.parts.append(data)

def plain(value):
    p=TextParser()
    p.feed(value or '')
    return ' '.join(' '.join(p.parts).split())

def public_link(value):
    try:
        u=urlsplit(value)
        return u.scheme in ('https','http') and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False

def parse_feed(data,source,limit=MAX_ITEMS):
    if len(data)>MAX_FEED: raise MediaError('Feed exceeds size limit')
    root=fromstring(data)
    local=lambda node:node.tag.split('}')[-1]
    result=[]
    for item in root.iter():
        if local(item) not in ('item','entry'): continue
        fields={local(n):n for n in item}
        def val(key):
            n=fields.get(key)
            return ''.join(n.itertext()) if n is not None else ''
        link=val('link')
        if not link:
            link=next((n.get('href','') for n in item if local(n)=='link' and n.get('rel','alternate')=='alternate'),'')
        if not public_link(link): continue
        text=plain(val('encoded') or val('content') or val('description') or val('summary'))
        if not text: continue
        result.append(Content(source,link,plain(val('title'))[:300],text[:30000],'rss',val('pubDate') or val('published') or val('updated')))
        if len(result)>=limit: break
    return result

class RSSConnector:
    """Trusted operator-provided HTTPS feed URL. Redirects are rejected."""
    def __init__(self,client,source,url):
        u=urlsplit(url)
        if u.scheme!='https' or not public_link(url) or u.port not in (None,443):
            raise MediaError('Use an authorized HTTPS feed on port 443')
        self.client,self.source,self.url=client,source,url
    async def collect(self):
        data=bytearray()
        async with self.client.stream('GET',self.url,follow_redirects=False,headers={'User-Agent':'VeriText-AI/0.6 (operator-authorized RSS reader)'}) as r:
            r.raise_for_status()
            async for chunk in r.aiter_bytes(chunk_size=16384):
                if len(data)+len(chunk)>MAX_FEED: raise MediaError('Feed exceeds size limit')
                data.extend(chunk)
        return parse_feed(bytes(data),self.source)

class JSONLConnector:
    """Offline export from authorized news/social APIs. No scraping or API credentials."""
    def __init__(self,path): self.path=Path(path)
    async def collect(self):
        if self.path.stat().st_size>MAX_FEED: raise MediaError('Export exceeds size limit')
        result=[]
        for line in self.path.read_text(encoding='utf-8').splitlines():
            if not line.strip(): continue
            row=json.loads(line)
            if row.get('kind') not in ('news','social') or not public_link(row['url']):
                raise MediaError('Invalid export record')
            result.append(Content(str(row['source'])[:200],row['url'],str(row.get('title',''))[:300],str(row['text'])[:30000],row['kind'],str(row.get('published',''))[:100]))
            if len(result)>=MAX_ITEMS: break
        return result

async def scan(connectors,analyze,seen=None,max_items=MAX_ITEMS):
    seen=set(seen or ())
    rows=[]
    errors=[]
    for connector in connectors:
        if len(rows)>=max_items: break
        try: items=await connector.collect()
        except Exception as exc:
            errors.append(type(exc).__name__)
            continue
        for item in items:
            if len(rows)>=max_items: break
            digest=hashlib.sha256(' '.join(item.text.split()).encode()).hexdigest()
            if digest in seen: continue
            seen.add(digest)
            row={'source':item.source,'url':item.url,'title':item.title,'kind':item.kind,
                 'published':item.published,'sha256_text':digest,
                 'retrieved_at':datetime.now(timezone.utc).isoformat()}
            if len(item.text)<30:
                row.update(status='insufficient',assessment='insuficiente',evidence=[])
            else:
                try:
                    report=await asyncio.wait_for(analyze(Request(text=item.text,context='Online content kind: '+item.kind+'. Extracted content may be partial; source and publication metadata are unverified.')),600)
                    row.update(status='analyzed',assessment=report['report']['assessment'],evidence=report['report']['evidence'],limitations=report['report']['limitations'])
                except Exception:
                    row.update(status='error',assessment=None,evidence=[])
            rows.append(row)
    return {'items':rows,'connector_errors':errors,'seen':sorted(seen),
            'limitations':['RSS and rss_fallback may contain summaries only; article extraction may be partial.','Flags are not proof of AI authorship. Short texts may abstain.']}
