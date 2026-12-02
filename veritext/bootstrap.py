import os
from .agents import build_agents
from .engine import InvestigationEngine
from .providers import OllamaProvider
from .tools import Registry, StyleTool, ContextTool, ComparisonTool, ParagraphTool

def build_engine(client, provider=None):
    if provider is None:
        provider = OllamaProvider(client, os.getenv('OLLAMA_MODEL','qwen2.5:7b'))
    return InvestigationEngine(build_agents(provider), Registry([
        StyleTool(),ContextTool(),ComparisonTool(),ParagraphTool()
    ]))
