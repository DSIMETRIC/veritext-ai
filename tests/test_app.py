import unittest
from app import metrics, app
from fastapi.testclient import TestClient
class Tests(unittest.TestCase):
    def test_metrics(self):
        self.assertEqual(metrics('Hola mundo. Hola.')['words'],3)
        self.assertEqual(metrics('')['words'],0)
    def test_health(self):
        self.assertEqual(TestClient(app).get('/health').json(),{'status':'ok'})
    def test_validation(self):
        self.assertEqual(TestClient(app).post('/analyze',json={'text':'x'}).status_code,422)
if __name__=='__main__': unittest.main()
