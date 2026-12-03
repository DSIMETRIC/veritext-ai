"""Opt-in article retrieval; exact host allowlist and mandatory egress proxy."""
import asyncio
import ipaddress
import socket
from dataclasses import replace
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from .media import MediaError

AGENT='VeriText-AI'
MAX_HTML=2*1024*1024

def validate_url(url,hosts):
    try:
        u=urlsplit(url)
        if u.scheme!='https' or u.hostname not in hosts or u.port not in (443,None) or u.username or u.password or u.fragment:
            raise ValueError()
        if not u.hostname or not u.hostname.isascii() or '\\' in url or any(ord(c)<33 for c in url):
            raise ValueError()
        return u.hostname
    except ValueError as exc:
        raise MediaError('Destination not authorized') from exc

async def public_dns(host):
    addresses=await asyncio.get_running_loop().getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise MediaError('Non-public DNS destination')

class ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.article=0
        self.hidden=0
        self.paragraph=0
        self.parts=[]
        self.paywall=False
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        marker=' '.join((attrs.get('class') or '',attrs.get('id') or '')).lower()
        if 'paywall' in marker or 'subscriber-only' in marker: self.paywall=True
        if tag in ('article','main'): self.article+=1
        if tag in ('script','style','nav','aside','footer','header','noscript'): self.hidden+=1
        if tag=='p' and self.article and not self.hidden: self.paragraph+=1
    def handle_endtag(self,tag):
        if tag in ('article','main') and self.article: self.article-=1
        if tag in ('script','style','nav','aside','footer','header','noscript') and self.hidden: self.hidden-=1
        if tag=='p' and self.paragraph:
            self.paragraph-=1
            self.parts.append('\n\n')
    def handle_data(self,data):
        if self.article and self.paragraph and not self.hidden: self.parts.append(data)

def extract_article(html):
    parser=ArticleParser()
    parser.feed(html)
    if parser.paywall: raise MediaError('Restricted article')
    text='\n\n'.join(' '.join(p.split()) for p in ''.join(parser.parts).split('\n\n') if p.strip())
    if len(text)<100: raise MediaError('Article body unavailable')
    return text[:30000]

class ArticleFetcher:
    def __init__(self,client,hosts,resolve=public_dns,delay=1):
        self.client,self.hosts,self.resolve=client,frozenset(hosts),resolve
        self.delay=max(1,delay)
        self.robots={}
    async def get(self,url,types,limit):
        host=validate_url(url,self.hosts)
        await self.resolve(host)
        await asyncio.sleep(self.delay)
        async with asyncio.timeout(30):
            async with self.client.stream('GET',url,follow_redirects=False,headers={'User-Agent':AGENT,'Accept':', '.join(types),'Accept-Encoding':'identity'}) as response:
                response.raise_for_status()
                if response.headers.get('content-type','').split(';')[0].strip().lower() not in types:
                    raise MediaError('Unexpected content type')
                if response.headers.get('content-encoding','identity').lower()!='identity':
                    raise MediaError('Compressed response rejected')
                data=bytearray()
                async for chunk in response.aiter_bytes(chunk_size=16384):
                    if len(data)+len(chunk)>limit: raise MediaError('Download limit exceeded')
                    data.extend(chunk)
                return bytes(data).decode('utf-8',errors='replace')
    async def fetch(self,url):
        host=validate_url(url,self.hosts)
        if host not in self.robots:
            robots=await self.get('https://'+host+'/robots.txt',('text/plain',),65536)
            rules=RobotFileParser()
            rules.parse(robots.splitlines())
            self.robots[host]=rules
        if not self.robots[host].can_fetch(AGENT,url): raise MediaError('Robots policy disallows URL')
        delay=self.robots[host].crawl_delay(AGENT) or 0
        if delay>60: raise MediaError('Crawl delay exceeds batch budget')
        if delay: await asyncio.sleep(delay)
        return extract_article(await self.get(url,('text/html','application/xhtml+xml'),MAX_HTML))

class ArticleConnector:
    def __init__(self,source,fetcher):
        self.source,self.fetcher=source,fetcher
    async def collect(self):
        items=await self.source.collect()
        result=[]
        for item in items:
            try:
                text=await self.fetcher.fetch(item.url)
                result.append(replace(item,text=text,kind='article'))
            except Exception:
                result.append(replace(item,kind='rss_fallback'))
        return result
