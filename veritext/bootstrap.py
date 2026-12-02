import os
from .agents import build_agents
from .engine import InvestigationEngine
from .providers import OllamaProvider
from .tools import Registry, StyleTool, ContextTool, ComparisonTool, ParagraphTool

from .detection import RepetitionTool, ClassifierTool

def build_engine(client, provider=None, classifier=None, extra_tools=()):
    if provider is None:
        provider = OllamaProvider(client, os.getenv('OLLAMA_MODEL','qwen2.5:7b'))
    tools = [StyleTool(),ContextTool(),ComparisonTool(),ParagraphTool(),RepetitionTool(),*extra_tools]
    if classifier is not None:
        tools.append(ClassifierTool(classifier))
    return InvestigationEngine(build_agents(provider), Registry(tools))
