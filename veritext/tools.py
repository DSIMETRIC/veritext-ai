import re
import statistics
from collections import Counter

def metrics(text):
    words = re.findall(r'\b\w+\b', text.lower())
    lengths = [len(re.findall(r'\b\w+\b', s)) for s in re.split(r'[.!?]+', text) if s.strip()]
    return {'words':len(words), 'lexical_diversity':round(len(set(words))/max(1,len(words)),3),
            'mean_sentence_words':round(statistics.mean(lengths),2) if lengths else 0,
            'sentence_length_sd':round(statistics.pstdev(lengths),2) if lengths else 0,
            'common_words':Counter(words).most_common(10)}

class StyleTool:
    name = 'style'
    description = 'Descriptive lexical and sentence statistics; not proof of AI.'
    def available(self, request): return True
    async def run(self, request): return metrics(request.text)

class ContextTool:
    name = 'context'
    description = 'User-supplied purpose and context, unverified.'
    def available(self, request): return bool(request.context.strip())
    async def run(self, request): return {'context':request.context}

class ComparisonTool:
    name = 'comparison'
    description = 'Descriptive comparison with user-supplied author samples.'
    def available(self, request): return bool(request.samples)
    async def run(self, request): return {'samples':[metrics(s) for s in request.samples]}

class ParagraphTool:
    name = 'paragraphs'
    description = 'Paragraph-level descriptive metrics, not classification.'
    def available(self, request): return True
    async def run(self, request):
        paragraphs = [p for p in re.split(r'\n\s*\n', request.text) if p.strip()]
        return {'paragraphs':[{'index':i, **metrics(p)} for i,p in enumerate(paragraphs[:30])],
                'truncated':len(paragraphs)>30}

class Registry:
    def __init__(self, tools):
        self.tools = {tool.name:tool for tool in tools}
        if len(self.tools)!=len(tools): raise ValueError('Duplicate tool name')
    def catalog(self, request):
        return {name:t.description for name,t in self.tools.items() if t.available(request)}
    def select(self, names, request):
        return [self.tools[n] for n in dict.fromkeys(names) if n in self.tools and self.tools[n].available(request)]
