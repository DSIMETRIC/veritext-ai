import unittest
from unittest.mock import patch, AsyncMock
import httpx
from veritext.articles import validate_url, extract_article, ArticleFetcher, ArticleConnector
from veritext.media import Content, MediaError

class ArticleTests(unittest.IsolatedAsyncioTestCase):
    def test_allowlist(self):
        self.assertEqual(validate_url('https://example.org/a',{'example.org'}),'example.org')
        for url in ('http://example.org/a','https://localhost/a','https://example.org.evil/a','https://user@example.org/a','https://example.org:8080/a'):
            with self.assertRaises(MediaError): validate_url(url,{'example.org'})
    def test_extract(self):
        text='Texto del artículo. '*20
        self.assertEqual(extract_article('<nav><p>menu</p></nav><article><p>'+text+'</p></article>'),text.strip())
    def test_paywall(self):
        with self.assertRaises(MediaError): extract_article('<article class="paywall"><p>'+'text '*100+'</p></article>')
    def test_missing_body(self):
        with self.assertRaises(MediaError): extract_article('<p>'+'text '*100+'</p>')
    async def test_robots_denied(self):
        calls=[]
        def handler(req):
            calls.append(req.url.path)
            return httpx.Response(200,headers={'content-type':'text/plain'},text='User-agent: *\nDisallow: /')
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            with patch('veritext.articles.asyncio.sleep',new=AsyncMock()):
                with self.assertRaises(MediaError): await ArticleFetcher(client,{'example.org'},resolve=AsyncMock()).fetch('https://example.org/a')
        self.assertEqual(calls,['/robots.txt'])
    async def test_fetch(self):
        def handler(req):
            if req.url.path=='/robots.txt': return httpx.Response(200,headers={'content-type':'text/plain'},text='User-agent: *\nDisallow:')
            return httpx.Response(200,headers={'content-type':'text/html'},text='<article><p>'+'text '*100+'</p></article>')
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            with patch('veritext.articles.asyncio.sleep',new=AsyncMock()):
                text=await ArticleFetcher(client,{'example.org'},resolve=AsyncMock()).fetch('https://example.org/a')
        self.assertEqual(len(text.split()),100)
    async def test_fallback(self):
        source=AsyncMock()
        source.collect.return_value=[Content('source','https://example.org/a','Title','summary')]
        fetcher=AsyncMock()
        fetcher.fetch.side_effect=MediaError('blocked')
        rows=await ArticleConnector(source,fetcher).collect()
        self.assertEqual(rows[0].kind,'rss_fallback')
    async def test_redirect(self):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(302,headers={'location':'https://other.example/'}))) as client:
            with patch('veritext.articles.asyncio.sleep',new=AsyncMock()):
                with self.assertRaises(httpx.HTTPStatusError): await ArticleFetcher(client,{'example.org'},resolve=AsyncMock()).fetch('https://example.org/a')
