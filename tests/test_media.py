import unittest
import httpx
from veritext.media import parse_feed, RSSConnector, Content, scan, MediaError

RSS=b'<rss><channel><item><title>News</title><link>https://example.org/a</link><description>&lt;p&gt;Article text&lt;/p&gt;</description></item></channel></rss>'
ATOM=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>News</title><link href="https://example.org/a"/><summary>Article text</summary></entry></feed>'

class FeedTests(unittest.IsolatedAsyncioTestCase):
    def test_rss(self):
        self.assertEqual(parse_feed(RSS,'test')[0].text,'Article text')
    def test_atom(self):
        self.assertEqual(parse_feed(ATOM,'test')[0].url,'https://example.org/a')
    def test_entities(self):
        with self.assertRaises(Exception): parse_feed(b'<!DOCTYPE x [<!ENTITY x "a">]><rss>&x;</rss>','test')
    def test_link_not_followed(self):
        self.assertEqual(parse_feed(RSS.replace(b'https://example.org/a',b'file:///tmp/x'),'test'),[])
    async def test_redirect_rejected(self):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r:httpx.Response(302,headers={'location':'http://localhost/'}))) as c:
            with self.assertRaises(httpx.HTTPStatusError): await RSSConnector(c,'test','https://example.org/rss').collect()
    async def test_dedup_and_errors(self):
        class Fake:
            async def collect(self): return [Content('test','https://example.org/a','Title','text '*30)]*2
        async def analyze(req): raise RuntimeError('test')
        r=await scan([Fake()],analyze)
        self.assertEqual(len(r['items']),1)
        self.assertEqual(r['items'][0]['status'],'error')
    async def test_report_and_prior_state(self):
        class Fake:
            async def collect(self): return [Content('test','https://example.org/a','Title','text '*30)]
        async def analyze(req): return {'report':{'assessment':'indicios ambiguos','evidence':[],'limitations':[]}}
        r=await scan([Fake()],analyze)
        self.assertEqual(r['items'][0]['assessment'],'indicios ambiguos')
        self.assertEqual((await scan([Fake()],analyze,r['seen']))['items'],[])
    async def test_short(self):
        class Fake:
            async def collect(self): return [Content('test','https://example.org/a','Title','short')]
        async def analyze(req): self.fail('Model must not run')
        self.assertEqual((await scan([Fake()],analyze))['items'][0]['status'],'insufficient')
