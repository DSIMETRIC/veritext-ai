"""Bounded registry of trusted specialist agents."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Specialist:
    name: str
    description: str
    agent: object
    required_tools: tuple = ()

class AgentRegistry:
    def __init__(self, specialists):
        self.items = {}
        for spec in specialists:
            if spec.name in self.items:
                raise ValueError('Duplicate specialist')
            self.items[spec.name] = spec

    def catalog(self, tools):
        return {name:spec.description for name,spec in self.items.items()
                if all(t in tools for t in spec.required_tools)}

    def select(self, names, tools, limit=3):
        allowed = self.catalog(tools)
        selected = [n for n in dict.fromkeys(names) if n in allowed]
        if not selected:
            selected = list(allowed)[:1]
        return selected[:limit]
