from typing import Literal, Optional, List
from pydantic import BaseModel, Field

VALID_ID_PATTERN = r"^agent-[a-z0-9-]{3,56}[a-z0-9]$"


class AgentPrompt(BaseModel):
    systemPrompt: Optional[str] = Field(
        description="System prompt to be used to start the conversation.", default=None
    )
    userPrompt: Optional[str] = Field(
        description="User prompt to be used to start the conversation.", default=None
    )


class AgentPersistence(BaseModel):
    db: Optional[str] = Field(
        description="Database to store memory in the tenant cluster.", default=None
    )
    collectionName: Optional[str] = Field(
        description="Collection name to store memory in the tenant cluster.",
        default=None,
    )


class MCPServers(BaseModel):
    name: str = Field(description="Name of the server")
    endpoint: str = Field(
        description="MCP SSE endpoint to connect. This should be a valid URL.",
        example="https://dataproducts-dev.asato.ai/mcp/sse",
    )
    tools: Optional[List[str]] = Field(
        description="List of tools to be used by the agent on this server. If not provided, all tools will be used.",
        default=[],
    )


class AgentConfig(BaseModel):
    id: str = Field(description="Unique id for the agent", pattern=VALID_ID_PATTERN)
    title: str = Field(description="User visible title for the agent")
    description: str = Field(description="User visible description for the agent")
    serviceUrl: str = Field(description="Service URL for the agent. ")
    mcpServers: Optional[List[MCPServers]] = Field(
        description="List of MCP servers to connect to. Each server should have a unique name and endpoint.",
        default=[],
    )
    type: Literal["conversational", "scheduled", "event"] = Field(
        description="Type of the agent"
    )
    role: Optional[List[Literal["mcp-server", "agent"]]] = Field(
        description="Role of the agent. This is used to determine the role of the agent.",
        default=None,
    )
    schedule: str = Field(
        "0 0 * * *",
        description="Cron schedule string matching Kubernetes format. Defaults to every day. Relevant only for scheduled agents.",
    )
    scope: Literal["global", "tenant"] = Field(
        description="Scope of the agent. Global agents are available to all tenants, tenant agents are available to a specific tenant"
    )
    prompts: Optional[AgentPrompt] = Field(
        description="Prompts that can be used by the agent", default=None
    )
    memory: Optional[AgentPersistence] = Field(
        description="Memory configuration for the agent", default=None
    )
    actions: Optional[Literal["event", "email"]] = Field(
        description="Type of actions the agent can take", default=None
    )
