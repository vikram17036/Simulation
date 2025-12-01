"""Agent State Management with Pydantic Validation."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class StateTransition(BaseModel):
    """State transition entry for history tracking."""
    
    timestamp: datetime = Field(default_factory=datetime.now)
    from_node: str
    to_node: str
    state_snapshot: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentState(BaseModel):
    """Agent state with Pydantic validation."""
    
    message: str = Field(..., min_length=1, description="Original tenant message")
    intent: Literal["booking", "maintenance", "ordering", "unknown"] = Field(
        default="unknown",
        description="Classified intent"
    )
    current_node: str = Field(..., description="Current processing node")
    output: Optional[str] = Field(default=None, description="Final response")
    history: List[StateTransition] = Field(default_factory=list, description="State transition history")
    retry_count: int = Field(default=0, ge=0, le=3, description="Current retry attempts")
    error: Optional[str] = Field(default=None, description="Error messages")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    
    @field_validator('intent')
    @classmethod
    def validate_intent(cls, v: str) -> str:
        """Validate intent is one of the allowed values."""
        allowed = ["booking", "maintenance", "ordering", "unknown"]
        if v not in allowed:
            return "unknown"
        return v
    
    def add_transition(self, from_node: str, to_node: str) -> None:
        """Add a state transition to history."""
        transition = StateTransition(
            from_node=from_node,
            to_node=to_node,
            state_snapshot={
                "intent": self.intent,
                "retry_count": self.retry_count,
                "current_node": self.current_node,
                "has_error": self.error is not None
            }
        )
        self.history.append(transition)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

