import os
from .agents import build_agents
from .engine import InvestigationEngine
from .providers import OllamaProvider
from .tools import Registry, StyleTool, ContextTool, ComparisonTool, ParagraphTool

from .detection import RepetitionTool, ClassifierTool
from .routing import ModelRouter
from .registry import AgentRegistry, Specialist
from .documents import DocumentTool

def build_engine(client, provider=None, classifier=None, extra_tools=(), providers=None, routes=None, extra_agents=()):
    if provider is None:
        provider = OllamaProvider(client, os.getenv('OLLAMA_MODEL','qwen2.5:7b'))
    tools = [StyleTool(),ContextTool(),ComparisonTool(),ParagraphTool(),RepetitionTool(),DocumentTool(),*extra_tools]
    if classifier is not None:
        tools.append(ClassifierTool(classifier))
    router = ModelRouter({'local':provider, **(providers or {})}, routes)
    agents = build_agents(provider, router)
    specialists = AgentRegistry([
        Specialist('linguistic','Language and style',agents['linguistic']),
        Specialist('contextual','Purpose and author context',agents['contextual']),
        Specialist('detection','Statistical and classifier signals',agents['detection']),
        Specialist('document','Document structure and mutable metadata',agents['document'],('document',)),
        *extra_agents
    ])
    if set(specialists.items) & {'planner','synthesis','critic'}:
        raise ValueError('Reserved agent name')
    return InvestigationEngine(agents, Registry(tools), specialists=specialists)
