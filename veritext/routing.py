"""Explicit, operator-controlled provider routing; no model-selected endpoints."""
class ModelRouter:
    def __init__(self, providers, routes=None, default='local'):
        self.providers = dict(providers)
        self.routes = dict(routes or {})
        self.default = default
        if default not in self.providers or any(v not in self.providers for v in self.routes.values()):
            raise ValueError('Unknown provider route')

    def resolve(self, agent_name):
        return self.providers[self.routes.get(agent_name,self.default)]
