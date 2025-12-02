"""Vapi LLM Webhook - OpenAI-Compatible Endpoint."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
import json
import time
import uuid
from typing import AsyncGenerator, Optional

from app.models.vapi_schemas import (
    OpenAIRequest,
    OpenAIResponse,
    OpenAIStreamResponse,
    Message,
    Usage,
    Choice,
    ChoiceMessage,
    DeltaMessage,
    StreamChoice
)
from app.agent.workflow import run_workflow
from app.utils.logger import logger
from app.db.crud import create_webhook_log
from app.db.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

router = APIRouter(prefix="/vapi-webhook", tags=["vapi"])


def extract_user_message(messages: list[Message]) -> str:
    """
    Extract the last user message from the conversation.
    
    Args:
        messages: List of conversation messages
        
    Returns:
        Last user message content
        
    Raises:
        ValueError: If no user message found
    """
    # Get all user messages
    user_messages = [msg for msg in messages if msg.role == "user"]
    
    if not user_messages:
        raise ValueError("No user message found in conversation")
    
    # Return the last user message
    return user_messages[-1].content


def estimate_tokens(text: str) -> int:
    """
    Estimate token count (rough approximation: 1 token ≈ 4 characters).
    
    Args:
        text: Text to estimate tokens for
        
    Returns:
        Estimated token count
    """
    return max(1, len(text) // 4)


def format_openai_response(
    content: str,
    model: str = "gpt-4o",
    prompt_tokens: int = 0,
    completion_tokens: int = 0
) -> OpenAIResponse:
    """
    Format LangGraph agent response as OpenAI-compatible response.
    
    Args:
        content: Agent response content
        model: Model identifier
        prompt_tokens: Estimated prompt tokens
        completion_tokens: Estimated completion tokens
        
    Returns:
        OpenAI-formatted response
    """
    response_id = f"chatcmpl-{uuid.uuid4().hex[:29]}"
    created = int(time.time())
    
    return OpenAIResponse(
        id=response_id,
        created=created,
        model=model,
        choices=[
            Choice(
                index=0,
                message=ChoiceMessage(
                    role="assistant",
                    content=content
                ),
                finish_reason="stop"
            )
        ],
        usage=Usage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens
        )
    )


async def generate_stream_chunks(
    content: str,
    response_id: str,
    model: str,
    created: int
) -> AsyncGenerator[str, None]:
    """
    Generate streaming response chunks in OpenAI format.
    
    Args:
        content: Full response content
        response_id: Response ID
        model: Model identifier
        created: Timestamp
        
    Yields:
        SSE-formatted data chunks
    """
    # Split content into words for chunking
    words = content.split()
    
    for i, word in enumerate(words):
        chunk = OpenAIStreamResponse(
            id=response_id,
            created=created,
            model=model,
            choices=[
                StreamChoice(
                    index=0,
                    delta=DeltaMessage(
                        content=word + (" " if i < len(words) - 1 else "")
                    ),
                    finish_reason=None if i < len(words) - 1 else "stop"
                )
            ]
        )
        yield f"data: {chunk.model_dump_json(exclude_none=True)}\n\n"
    
    # Send final done message
    yield "data: [DONE]\n\n"


@router.post("/chat/completions")
async def vapi_llm_webhook(
    request: OpenAIRequest,
    req: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    OpenAI-compatible endpoint for Vapi to call during voice conversations.
    
    This endpoint:
    1. Validates OpenAI-format request using Pydantic
    2. Extracts user message from conversation
    3. Processes through LangGraph agent workflow
    4. Returns OpenAI-format response
    
    Supports both streaming and non-streaming responses.
    """
    # Capture full request payload for logging
    try:
        request_payload = await req.json()
    except:
        request_payload = request.model_dump()
    
    request_id = f"req-{uuid.uuid4().hex[:16]}"
    
    # Extract conversation ID if present in headers or payload
    conversation_id = request.user or req.headers.get("x-conversation-id")
    
    logger.info(
        "vapi_llm_webhook",
        f"Received Vapi LLM webhook request: {request_id}",
        {
            "request_id": request_id,
            "model": request.model,
            "message_count": len(request.messages),
            "stream": request.stream,
            "conversation_id": conversation_id
        }
    )
    
    try:
        # Extract user message from conversation
        user_message = extract_user_message(request.messages)
        
        logger.info(
            "vapi_llm_webhook",
            f"Extracted user message: {user_message[:50]}...",
            {
                "request_id": request_id,
                "message_length": len(user_message),
                "conversation_length": len(request.messages)
            }
        )
        
        # Process through LangGraph workflow
        agent_state = await run_workflow(user_message)
        
        # Get agent response
        agent_response = agent_state.get("output", "I apologize, but I couldn't process your request.")
        intent = agent_state.get("intent", "unknown")
        
        # Estimate tokens
        prompt_tokens = estimate_tokens(user_message)
        completion_tokens = estimate_tokens(agent_response)
        total_tokens = prompt_tokens + completion_tokens
        
        # Store webhook log in database
        try:
            await create_webhook_log(
                db=db,
                webhook_type="vapi_llm",
                request_id=request_id,
                request_payload=request_payload,
                response_payload={"content": agent_response, "intent": intent},
                tokens_used=total_tokens,
                status="success",
                conversation_id=conversation_id
            )
        except Exception as db_error:
            logger.warning(
                "vapi_llm_webhook",
                f"Failed to store webhook log: {str(db_error)}",
                {"request_id": request_id}
            )
        
        # Handle streaming response
        if request.stream:
            response_id = f"chatcmpl-{uuid.uuid4().hex[:29]}"
            created = int(time.time())
            
            logger.info(
                "vapi_llm_webhook",
                f"Returning streaming response: {request_id}",
                {"request_id": request_id, "response_id": response_id}
            )
            
            return StreamingResponse(
                generate_stream_chunks(
                    agent_response,
                    response_id,
                    request.model,
                    created
                ),
                media_type="text/event-stream"
            )
        
        # Non-streaming response
        openai_response = format_openai_response(
            content=agent_response,
            model=request.model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens
        )
        
        logger.info(
            "vapi_llm_webhook",
            f"Returning response to Vapi: {request_id}",
            {
                "request_id": request_id,
                "response_id": openai_response.id,
                "tokens": openai_response.usage.total_tokens if openai_response.usage else 0
            }
        )
        
        return openai_response.model_dump(exclude_none=True)
        
    except ValueError as e:
        # Validation error
        error_msg = str(e)
        logger.error(
            "vapi_llm_webhook",
            f"Validation error: {error_msg}",
            {"request_id": request_id, "error": error_msg}
        )
        
        # Store error in database
        try:
            await create_webhook_log(
                db=db,
                webhook_type="vapi_llm",
                request_id=request_id,
                request_payload=request_payload,
                response_payload={"error": error_msg},
                status="error",
                error_message=error_msg,
                conversation_id=conversation_id
            )
        except:
            pass
        
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": error_msg,
                    "type": "invalid_request_error",
                    "code": "invalid_message"
                }
            }
        )
    
    except Exception as e:
        # Processing error
        error_msg = str(e)
        logger.error(
            "vapi_llm_webhook",
            f"Processing error: {error_msg}",
            {
                "request_id": request_id,
                "error": error_msg,
                "error_type": type(e).__name__
            }
        )
        
        # Store error in database
        try:
            await create_webhook_log(
                db=db,
                webhook_type="vapi_llm",
                request_id=request_id,
                request_payload=request_payload,
                response_payload={"error": error_msg},
                status="error",
                error_message=error_msg,
                conversation_id=conversation_id
            )
        except:
            pass
        
        # Return OpenAI-format error
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": "Internal server error processing request",
                    "type": "server_error",
                    "code": "internal_error"
                }
            }
        )

