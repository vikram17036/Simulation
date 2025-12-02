"""Pydantic Models for Vapi OpenAI-Compatible API."""

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Literal, Dict, Any


# OpenAI-compatible Request Models
class Message(BaseModel):
    """Message in conversation."""
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    name: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None


class OpenAIRequest(BaseModel):
    """OpenAI Chat Completions API request format."""
    model: str = Field(..., description="Model identifier")
    messages: List[Message] = Field(..., min_length=1, description="Conversation messages")
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=None, gt=0)
    stream: Optional[bool] = Field(default=False)
    top_p: Optional[float] = Field(default=1.0, ge=0.0, le=1.0)
    frequency_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0)
    presence_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0)
    stop: Optional[List[str]] = None
    user: Optional[str] = None
    
    @field_validator('messages')
    @classmethod
    def validate_messages(cls, v: List[Message]) -> List[Message]:
        """Ensure at least one user message exists."""
        user_messages = [msg for msg in v if msg.role == "user"]
        if not user_messages:
            raise ValueError("At least one user message is required")
        return v


# OpenAI-compatible Response Models
class Usage(BaseModel):
    """Token usage information."""
    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)


class ChoiceMessage(BaseModel):
    """Message in response choice."""
    role: Literal["assistant"]
    content: str


class Choice(BaseModel):
    """Response choice."""
    index: int = Field(ge=0)
    message: ChoiceMessage
    finish_reason: Optional[Literal["stop", "length", "tool_calls", "content_filter"]] = None


class OpenAIResponse(BaseModel):
    """OpenAI Chat Completions API response format."""
    id: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int  # Unix timestamp
    model: str
    choices: List[Choice] = Field(..., min_length=1)
    usage: Optional[Usage] = None
    
    @field_validator('created')
    @classmethod
    def validate_created(cls, v: int) -> int:
        """Ensure created is a valid timestamp."""
        if v < 0:
            raise ValueError("Created timestamp must be positive")
        return v


# Streaming Response Models
class DeltaMessage(BaseModel):
    """Delta message for streaming."""
    role: Optional[Literal["assistant"]] = None
    content: Optional[str] = None


class StreamChoice(BaseModel):
    """Streaming response choice."""
    index: int
    delta: DeltaMessage
    finish_reason: Optional[Literal["stop", "length", "tool_calls"]] = None


class OpenAIStreamResponse(BaseModel):
    """OpenAI streaming response format."""
    id: str
    object: Literal["chat.completion.chunk"] = "chat.completion.chunk"
    created: int
    model: str
    choices: List[StreamChoice]

