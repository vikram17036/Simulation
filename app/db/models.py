"""SQLAlchemy Database Models."""

from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, Boolean, Float
from sqlalchemy.sql import func
from datetime import datetime
from app.db.database import Base


class Tenant(Base):
    """Tenant model for storing tenant information."""
    
    __tablename__ = "tenants"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(String, unique=True, index=True, nullable=False)
    phone_number = Column(String, nullable=True, index=True)
    email = Column(String, nullable=True, index=True)
    name = Column(String, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Request(Base):
    """Request model for storing all tenant requests."""
    
    __tablename__ = "requests"
    
    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(String, unique=True, index=True, nullable=False)
    tenant_id = Column(String, index=True, nullable=True)
    message = Column(Text, nullable=False)
    intent = Column(String, index=True, nullable=False)  # booking, maintenance, ordering, unknown
    status = Column(String, default="pending", index=True)  # pending, processing, completed, failed
    output = Column(Text, nullable=True)
    request_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=func.now(), index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Ticket(Base):
    """Ticket model for maintenance and ordering requests."""
    
    __tablename__ = "tickets"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String, unique=True, index=True, nullable=False)
    request_id = Column(String, index=True, nullable=False)
    ticket_type = Column(String, nullable=False)  # maintenance, ordering
    priority = Column(String, default="normal", index=True)  # urgent, high, normal, low
    status = Column(String, default="open", index=True)  # open, in_progress, completed, closed
    ticket_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=func.now(), index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class WebhookLog(Base):
    """Webhook log model for tracking all webhook calls."""
    
    __tablename__ = "webhook_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    webhook_type = Column(String, index=True, nullable=False)  # vapi_llm, vapi_request, make
    request_id = Column(String, index=True, nullable=True)
    conversation_id = Column(String, index=True, nullable=True)
    request_payload = Column(JSON, nullable=True)
    response_payload = Column(JSON, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    status = Column(String, index=True, nullable=False)  # success, error, pending
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now(), index=True)

