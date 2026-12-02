import unittest
import httpx
from veritext.providers import OllamaProvider
from veritext.domain import Plan
from veritext.ports import ModelError

class ProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_structured_response(self):
        def handler(request):
            self.assertEqual(request.url.path,'/api/chat')
            return httpx.Response(200,json={'message':{'content':'{"tools":["style"]}'}})
        async with httpx.AsyncClient(base_url='http://test',transport=httpx.MockTransport(handler)) as client:
            result=await OllamaProvider(client,'fake').generate('test',{},Plan)
        self.assertEqual(result.tools,['style'])
    async def test_invalid_response(self):
        async with httpx.AsyncClient(base_url='http://test',transport=httpx.MockTransport(
            lambda r:httpx.Response(200,json={'message':{'content':'invalid'}}))) as client:
            with self.assertRaises(ModelError):
                await OllamaProvider(client,'fake').generate('test',{},Plan)
