import unittest
from veritext.bootstrap import build_engine
from veritext.domain import Request, Plan, Finding, Report, Evidence
from veritext.tools import Registry, StyleTool, ContextTool, ComparisonTool, ParagraphTool
from veritext.ports import ModelError

class FakeProvider:
    def __init__(self, quote='texto', fail=False):
        self.quote, self.fail, self.calls = quote, fail, []
    async def generate(self, instructions, data, schema):
        self.calls.append(schema)
        if self.fail: raise ModelError('offline')
        if schema is Plan: return Plan(tools=['paragraphs','context','comparison','unknown','style'])
        if schema is Finding: return Finding(evidence=[],limitations=[])
        return Report(assessment='indicios ambiguos',evidence=[Evidence(
            quote=self.quote,observation='observación',alternative='edición humana')],
            limitations=[],summary='Investigación experimental')

class EngineTests(unittest.IsolatedAsyncioTestCase):
    async def test_full_workflow(self):
        fake = FakeProvider()
        result = await build_engine(None,fake).analyze(Request(text='texto '*110,context='ensayo',samples=['muestra']))
        self.assertEqual(len(fake.calls),6)
        self.assertEqual(set(result['tools_used']),{'style','paragraphs','context','comparison','repetition'})
        self.assertEqual(result['report']['assessment'],'indicios ambiguos')
    async def test_short_abstains_without_model(self):
        fake = FakeProvider()
        result = await build_engine(None,fake).analyze(Request(text='texto '*10))
        self.assertEqual(result['report']['assessment'],'insuficiente')
        self.assertEqual(fake.calls,[])
    async def test_invalid_quote_abstains(self):
        result = await build_engine(None,FakeProvider('inventada')).analyze(Request(text='texto '*110))
        self.assertEqual(result['report']['assessment'],'insuficiente')
        self.assertEqual(result['report']['evidence'],[])
    async def test_model_failure(self):
        with self.assertRaises(ModelError):
            await build_engine(None,FakeProvider(fail=True)).analyze(Request(text='texto '*110))
    async def test_registry_allowlist(self):
        registry=Registry([StyleTool(),ContextTool(),ComparisonTool()])
        selected=registry.select(['style','style','unknown','context'],Request(text='texto '*10))
        self.assertEqual([t.name for t in selected],['style'])
    async def test_paragraph_metrics(self):
        result=await ParagraphTool().run(Request(text='primer párrafo largo\n\nsegundo párrafo largo'))
        self.assertEqual(len(result['paragraphs']),2)
    def test_duplicate_registry(self):
        with self.assertRaises(ValueError): Registry([StyleTool(),StyleTool()])
