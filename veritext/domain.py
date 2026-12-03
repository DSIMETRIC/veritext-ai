from typing import Literal, Annotated
from pydantic import BaseModel, Field

class Request(BaseModel):
    text: str = Field(min_length=30, max_length=30000)
    context: str = Field(default='', max_length=6000)
    samples: list[Annotated[str, Field(max_length=12000)]] = Field(default_factory=list, max_length=5)

class DocumentRequest(Request):
    document: dict

class Plan(BaseModel):
    tools: list[str] = Field(max_length=8)
    agents: list[str] = Field(default_factory=lambda: ['linguistic','contextual','detection'], max_length=8)

class Evidence(BaseModel):
    quote: str
    observation: str
    alternative: str

class Report(BaseModel):
    assessment: Literal['insuficiente','indicios ambiguos','indicios de asistencia IA']
    evidence: list[Evidence]
    limitations: list[str]
    summary: str

class Finding(BaseModel):
    evidence: list[Evidence]
    limitations: list[str]
