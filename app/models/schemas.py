"""Pydantic Models for API Validation."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class TenantRequest(BaseModel):
    """Request model for tenant message."""
    
    message: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Tenant message to process"
    )
    tenant_id: Optional[str] = Field(
        default=None,
        description="Optional tenant identifier"
    )
    
    @field_validator('message')
    @classmethod
    def validate_message_not_empty(cls, v: str) -> str:
        """Ensure message is not just whitespace."""
        if not v.strip():
            raise ValueError("Message cannot be empty or only whitespace")
        return v.strip()


class LogEntry(BaseModel):
    """Structured log entry model."""
    
    timestamp: datetime = Field(default_factory=datetime.now)
    level: str = Field(..., description="Log level (INFO, WARNING, ERROR)")
    node: str = Field(..., description="Node name")
    message: str = Field(..., description="Log message")
    data: Dict[str, Any] = Field(default_factory=dict, description="Additional log data")
    
    @field_validator('level')
    @classmethod
    def validate_level(cls, v: str) -> str:
        """Validate log level."""
        allowed = ["INFO", "WARNING", "ERROR", "DEBUG"]
        if v.upper() not in allowed:
            return "INFO"
        return v.upper()
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class StateTransitionResponse(BaseModel):
    """State transition model for API response."""
    
    timestamp: datetime
    from_node: str
    to_node: str
    state_snapshot: Dict[str, Any]
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentStateResponse(BaseModel):
    """Agent state model for API response."""
    
    message: str
    intent: str
    current_node: str
    output: Optional[str]
    retry_count: int
    error: Optional[str]
    metadata: Dict[str, Any]
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentResponse(BaseModel):
    """Response model for agent execution."""
    
    request_id: str = Field(..., description="Unique request identifier")
    output: str = Field(..., description="Final agent output")
    logs: List[LogEntry] = Field(..., description="Structured log entries")
    state_transitions: List[StateTransitionResponse] = Field(..., description="State transitions")
    final_state: AgentStateResponse = Field(..., description="Final agent state")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class RequestStatusResponse(BaseModel):
    """Request status response model."""
    
    request_id: str
    tenant_id: Optional[str]
    message: str
    intent: str
    status: str  # pending, processing, completed, failed
    output: Optional[str]
    metadata: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class HealthResponse(BaseModel):
    """Health check response model."""
    
    status: str = Field(default="healthy", description="Service status")
    timestamp: datetime = Field(default_factory=datetime.now)
    version: str = Field(default="1.0.0", description="API version")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ErrorResponse(BaseModel):
    """Error response model."""
    
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Error details")
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

