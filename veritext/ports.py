from typing import Protocol, TypeVar
from pydantic import BaseModel
from .domain import Request

T = TypeVar('T', bound=BaseModel)

class ModelError(Exception):
    pass

class ModelProvider(Protocol):
    async def generate(self, instructions: str, data: dict, schema: type[T]) -> T: ...

class Tool(Protocol):
    name: str
    description: str
    def available(self, request: Request) -> bool: ...
    async def run(self, request: Request) -> dict: ...
