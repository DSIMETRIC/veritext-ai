"""Deterministic signals and an optional classifier port. No trained weights bundled."""
import re
from collections import Counter
from typing import Protocol

class Classifier(Protocol):
    async def predict(self, text: str) -> dict: ...

class RepetitionTool:
    name = 'repetition'
    description = 'Repeated word trigrams and sentence openings; descriptive only.'
    def available(self, request): return True
    async def run(self, request):
        words = re.findall(r'\b\w+\b', request.text.casefold())
        counts = Counter(zip(words, words[1:], words[2:]))
        total = sum(counts.values())
        return {'trigram_count':total,
                'repeated_trigram_fraction':sum(n-1 for n in counts.values())/max(1,total),
                'examples':[{'phrase':' '.join(k),'count':v} for k,v in counts.most_common(5) if v>1],
                'interpretation':'Descriptive metric, not an AI probability.'}

class ClassifierTool:
    name = 'classifier'
    description = 'Optional externally configured classifier; scores depend on its validation domain.'
    def __init__(self, classifier: Classifier): self.classifier = classifier
    def available(self, request): return True
    async def run(self, request):
        return {'output':await self.classifier.predict(request.text),
                'interpretation':'Model-specific signal, not proof of authorship.'}
