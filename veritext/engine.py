import asyncio
from .tools import metrics
from .registry import AgentRegistry, Specialist

class InvestigationEngine:
    def __init__(self, agents, registry, max_concurrency=2, specialists=None):
        self.agents, self.registry = agents, registry
        self.slots = asyncio.Semaphore(max_concurrency)
        self.specialists = specialists if specialists is not None else AgentRegistry([Specialist(n,n,agents[n]) for n in ('linguistic','contextual','detection')])

    async def call(self, name, data):
        async with self.slots:
            agent = self.specialists.items[name].agent if name in self.specialists.items else self.agents[name]
            return await agent.run(data)

    async def analyze(self, request):
        style = metrics(request.text)
        if style['words'] < 100:
            return {'report':{'assessment':'insuficiente','evidence':[],
                'limitations':['Texto demasiado corto; prototipo no calibrado.'],
                'summary':'No hay evidencia suficiente para determinar autoría.'},
                'metrics':style,'tools_used':['style'],'agents_used':[]}
        data = request.model_dump()
        catalog = self.registry.catalog(request)
        plan = await self.call('planner', {'input':data,'catalog':catalog,'agents':self.specialists.catalog(catalog)})
        document_tools = ['document'] if 'document' in catalog else []
        selected = self.registry.select(['style', 'repetition', *document_tools, *plan.tools], request)
        values = await asyncio.gather(*(t.run(request) for t in selected))
        results = dict(zip((t.name for t in selected), values))
        payload = {'input':data,'tools':results}
        names = self.specialists.select([*document_tools,*plan.agents],results)
        findings = await asyncio.gather(*(self.call(n,payload) for n in names))
        draft = await self.call('synthesis',{**payload,'findings':[{'agent':n,'finding':f.model_dump()} for n,f in zip(names,findings)]})
        report = await self.call('critic',{**payload,'draft':draft.model_dump()})
        valid = [e for e in report.evidence if e.quote.strip() and e.quote in request.text]
        if len(valid)!=len(report.evidence) or not valid:
            report.assessment = 'insuficiente'
            report.summary = 'No hay evidencia textual verificable suficiente para determinar autoría.'
        report.evidence = valid
        report.limitations.append('Prototipo no calibrado; no demuestra autoría ni debe usarse para sanciones.')
        return {'report':report.model_dump(),'metrics':style,'tools_used':list(results),
                'agents_used':['planner',*names,'synthesis','critic']}
