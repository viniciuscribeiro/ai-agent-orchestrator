from typing import Literal

from pydantic import BaseModel, Field, model_validator


class AgentInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    role: str = Field(min_length=1, max_length=100)
    prompt: str = Field(min_length=1, max_length=4000)


class Node(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,40}$")
    agent_id: str
    depends_on: list[str] = Field(default_factory=list, max_length=12)
    approval: bool = False
    tool: Literal["none", "word_count"] = "none"
    timeout_seconds: int = Field(default=30, ge=1, le=120)
    retries: int = Field(default=1, ge=0, le=3)


class WorkflowInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    nodes: list[Node] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def validate_dag(self):
        ids = [node.id for node in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError("Node identifiers must be unique")
        pending = {node.id: set(node.depends_on) for node in self.nodes}
        if any(dep not in ids for deps in pending.values() for dep in deps):
            raise ValueError("Unknown dependency")
        resolved: set[str] = set()
        while pending:
            ready = [key for key, deps in pending.items() if deps <= resolved]
            if not ready:
                raise ValueError("Workflow must be acyclic")
            for key in ready:
                resolved.add(key)
                del pending[key]
        return self


class RunInput(BaseModel):
    workflow_id: str
    task: str = Field(min_length=3, max_length=8000)
    mode: Literal["demo", "ollama"] = "demo"
    token_budget: int = Field(default=4096, ge=128, le=32000)


class ApprovalInput(BaseModel):
    approved: bool
