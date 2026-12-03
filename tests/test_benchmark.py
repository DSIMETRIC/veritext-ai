import unittest
import tempfile
from pathlib import Path
from veritext.benchmark import Example, load_dataset, summarize, evaluate

def row(label,prediction):
    return {'label':label,'prediction':prediction}

class BenchmarkTests(unittest.IsolatedAsyncioTestCase):
    def test_denominators(self):
        r=summarize([row('human','flagged'),row('human','abstain'),row('ai','flagged'),row('ai','error'),row('hybrid','flagged')])
        self.assertEqual(r['human_false_positive_rate'],0.5)
        self.assertEqual(r['ai_flag_rate'],0.5)
        self.assertAlmostEqual(r['flag_precision'],2/3)
        self.assertEqual(r['abstention_rate'],0.2)
        self.assertEqual(r['error_rate'],0.2)
    def test_empty_class(self):
        self.assertIsNone(summarize([row('ai','abstain')])['human_false_positive_rate'])
    def test_no_flags(self):
        self.assertIsNone(summarize([row('human','abstain')])['flag_precision'])
    def test_duplicate_ids(self):
        example=Example(id='a',text='texto '*20,label='human',language='es',genre='essay',group='g')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.jsonl'
            p.write_text(example.model_dump_json()+'\n'+example.model_dump_json(),encoding='utf-8')
            with self.assertRaises(ValueError): load_dataset(p)
    async def test_evaluate_slices_and_errors(self):
        examples=[Example(id=str(i),text='texto '*20+str(i),label=l,language=lang,genre='essay',group=str(i)) for i,(l,lang) in enumerate([('human','es'),('ai','en'),('hybrid','es')])]
        async def analyze(req):
            if req.text.endswith('2'): raise RuntimeError('test')
            return {'report':{'assessment':'indicios ambiguos' if req.text.endswith('0') else 'indicios de asistencia IA'}}
        r=await evaluate(examples,analyze)
        self.assertEqual(r['overall']['n'],3)
        self.assertEqual(r['slices']['language']['es']['n'],2)
        self.assertEqual([x['prediction'] for x in r['rows']],['abstain','flagged','error'])
        self.assertNotIn('text',r['rows'][0])
