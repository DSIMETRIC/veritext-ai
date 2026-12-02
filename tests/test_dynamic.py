import unittest
from veritext.routing import ModelRouter
from veritext.registry import AgentRegistry, Specialist
from veritext.classifier import NaiveBayesClassifier

class DynamicTests(unittest.TestCase):
    def test_default_route(self):
        self.assertEqual(ModelRouter({'local':1}).resolve('critic'),1)
    def test_specific_route(self):
        self.assertEqual(ModelRouter({'local':1,'other':2},{'critic':'other'}).resolve('critic'),2)
    def test_invalid_route(self):
        with self.assertRaises(ValueError): ModelRouter({'local':1},{'critic':'missing'})
    def test_selection(self):
        r=AgentRegistry([Specialist('a','A',object()),Specialist('b','B',object(),('classifier',))])
        self.assertEqual(r.select(['unknown','b','a','a'],{}),['a'])
        self.assertEqual(r.select(['b','a'],{'classifier':{}},1),['b'])
    def test_fallback(self):
        r=AgentRegistry([Specialist('a','A',object())])
        self.assertEqual(r.select(['unknown'],{}),['a'])
    def test_duplicates(self):
        a=Specialist('a','A',object())
        with self.assertRaises(ValueError): AgentRegistry([a,a])
    def test_classifier(self):
        m=NaiveBayesClassifier([('gato gato perro',0),('modelo modelo algoritmo',1)])
        self.assertGreater(m.score('modelo modelo')['score'],m.score('gato gato')['score'])
        self.assertIsNone(m.score('desconocido')['score'])
    def test_missing_class(self):
        with self.assertRaises(ValueError): NaiveBayesClassifier([('texto',0)])
