from asato.agents.core.state import AgentState
from asato.agents.core.agents import AsatoAgent
from fastapi import APIRouter, status
from agents.utils.config import Settings
from langchain_core.messages import HumanMessage
from agents.utils.logger import logger
from fastapi import APIRouter, status
from fastapi import APIRouter, status
from agents.schemas.agent_response import AgentResponse
from agents.tools.websearch import websearch
from fastapi import APIRouter, HTTPException, status, Request
import uuid
import json
import re


router = APIRouter(prefix="/api/v1", tags=["agents"])


async def send_agent_response(
    websocket, session_id, response_type, message, suggestions=None
):
    response_data = AgentResponse(
        sessionId=session_id,
        responseType=response_type,
        message=message,
        suggestions=suggestions if suggestions is not None else [],
    )
    await websocket.send_text(response_data.model_dump_json())


# liveness /healthz
@router.get("/healthz", status_code=status.HTTP_200_OK)
async def health_check():
    """Health check endpoint to verify the service is running."""
    return {"status": "ok"}


# readiness /readyz
@router.get("/readyz", status_code=status.HTTP_200_OK)
async def readiness_check():
    """Readiness check endpoint to verify the service is ready to accept requests."""
    return {"status": "ready"}


@router.post("/chat")
async def start(request: Request):
    """This will be used for conversational agents to start the agent with a user message."""
    # Get userPrompt from the input request
    user_prompt = None
    try:
        data = await request.json()
        user_prompt = data.get("userPrompt")
        if not user_prompt:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing required field: userPrompt",
            )
    except Exception as e:
        logger.error(f"Error parsing request data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid request data",
        )
    # Load agent configuration
    agent_config = Settings().AGENT_CONFIG

    # FIXME - this is a temporary fix to ensure the agent type is not 'scheduled'
    # This should be replaced with a proper configuration validation
    if agent_config.type == "scheduled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid agent type. Expected other than scheduled, got '{agent_config.type}'",
        )
    # Get headers from the request object
    tenant_id = request.headers.get("x-tenant-id")
    token = request.headers.get("Authorization")
    session_id = request.headers.get("x-session-id", "session-foo")

    missing_headers = []
    if not tenant_id:
        missing_headers.append("x-tenant-id")
    if not token:
        missing_headers.append("Authorization")
    if not session_id:
        missing_headers.append("x-session-id")
    if missing_headers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing one or more required headers: {', '.join(missing_headers)}",
        )

    state = AgentState(
        session_id=session_id,
        messages=[],
        step=agent_config.steps[0].name,
        steps=[step.name for step in agent_config.steps],
    )

    # By default, use the userPrompt from the agent config if user_prompt is not provided
    if user_prompt is None:
        user_prompt = agent_config.userPrompt
    data = {"message": user_prompt}
    logger.debug(f"Received user message: {data['message']}")

    user_message = HumanMessage(content=data["message"], id=str(uuid.uuid4()))
    state.messages.clear()
    state.messages.append(user_message)

    tools = [websearch]
    headers = {"X-Tenant-ID": tenant_id, "Authorization": token}

    # Create and use the AsatoAgent
    asato_agent = AsatoAgent(agent_config, tools, headers)
    await asato_agent.initialize()

    try:
        logger.debug(f"Starting agent with user message: {user_message.content}")

        # Collect all chunks from the agent's response
        chunks = [
            chunk
            async for chunk in asato_agent.run(
                state, data, stream=False, stream_size=10
            )
        ]

        # Join the chunks into a single response string
        raw_response = "".join(str(chunk) for chunk in chunks)
        json_dumps = json.dumps(raw_response)
        # raw_response is the string
        ai_message_contents = re.findall(
            r"AIMessage\(content='(.*?)'", json_dumps, re.DOTALL
        )
        if ai_message_contents:
            last_ai_content = ai_message_contents[-1].strip()
            return {"response": last_ai_content}
        else:
            return {"response": ""}

    except Exception as e:
        # Handle the exception
        logger.error(f"Error starting agent: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start agent",
        )
    finally:
        # Cleanup
        logger.info("Closing MCP client")
        await asato_agent.cleanup()
