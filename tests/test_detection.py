import unittest
from veritext.detection import RepetitionTool, ClassifierTool
from veritext.domain import Request
from veritext.bootstrap import build_engine

class FakeClassifier:
    async def predict(self, text):
        return {'model':'test','score':0.4}

class DetectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_repetition(self):
        r=await RepetitionTool().run(Request(text='uno dos tres '*20))
        self.assertGreater(r['repeated_trigram_fraction'],0)
        self.assertLessEqual(r['repeated_trigram_fraction'],1)
    async def test_empty_trigrams(self):
        r=await RepetitionTool().run(Request(text=' '*30))
        self.assertEqual(r['repeated_trigram_fraction'],0)
    async def test_classifier_adapter(self):
        r=await ClassifierTool(FakeClassifier()).run(Request(text='texto '*20))
        self.assertEqual(r['output']['model'],'test')
    def test_optional_classifier_registration(self):
        req=Request(text='texto '*20)
        self.assertNotIn('classifier',build_engine(None,object()).registry.catalog(req))
        self.assertIn('classifier',build_engine(None,object(),classifier=FakeClassifier()).registry.catalog(req))
