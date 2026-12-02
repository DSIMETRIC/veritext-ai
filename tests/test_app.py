import unittest
from unittest.mock import AsyncMock
from app import metrics, app
from fastapi.testclient import TestClient
from veritext.ports import ModelError

class Tests(unittest.TestCase):
    def test_metrics(self):
        self.assertEqual(metrics('Hola mundo. Hola.')['words'],3)
        self.assertEqual(metrics('')['words'],0)
    def test_health(self):
        with TestClient(app) as client:
            self.assertEqual(client.get('/health').json(),{'status':'ok'})
    def test_validation(self):
        with TestClient(app) as client:
            self.assertEqual(client.post('/analyze',json={'text':'x'}).status_code,422)
    def test_short_text(self):
        with TestClient(app) as client:
            response=client.post('/analyze',json={'text':'texto '*10})
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()['report']['assessment'],'insuficiente')
    def test_provider_error(self):
        with TestClient(app) as client:
            app.state.engine.analyze=AsyncMock(side_effect=ModelError('offline'))
            self.assertEqual(client.post('/analyze',json={'text':'texto '*110}).status_code,503)
if __name__=='__main__': unittest.main()
