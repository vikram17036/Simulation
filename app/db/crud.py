"""Database CRUD Operations."""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, Dict, Any
from datetime import datetime
import uuid

from app.db.models import Request, Tenant, Ticket, WebhookLog


async def create_request(
    db: AsyncSession,
    tenant_id: Optional[str],
    message: str,
    intent: str,
    status: str = "pending"
) -> Request:
    """Create a new request."""
    request_id = f"req-{uuid.uuid4().hex[:16]}"
    
    request = Request(
        request_id=request_id,
        tenant_id=tenant_id,
        message=message,
        intent=intent,
        status=status
    )
    
    db.add(request)
    await db.commit()
    await db.refresh(request)
    return request


async def get_request(db: AsyncSession, request_id: str) -> Optional[Request]:
    """Get request by request_id."""
    result = await db.execute(
        select(Request).where(Request.request_id == request_id)
    )
    return result.scalar_one_or_none()


async def update_request_status(
    db: AsyncSession,
    request_id: str,
    status: str,
    output: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Optional[Request]:
    """Update request status and output."""
    request = await get_request(db, request_id)
    if request:
        request.status = status
        if output:
            request.output = output
        if metadata:
            if request.request_metadata:
                request.request_metadata.update(metadata)
            else:
                request.request_metadata = metadata
        request.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(request)
    return request


async def create_ticket(
    db: AsyncSession,
    request_id: str,
    ticket_type: str,
    priority: str = "normal",
    metadata: Optional[Dict[str, Any]] = None
) -> Ticket:
    """Create a new ticket."""
    ticket_id = f"TICKET-{uuid.uuid4().hex[:8].upper()}"
    
    ticket = Ticket(
        ticket_id=ticket_id,
        request_id=request_id,
        ticket_type=ticket_type,
        priority=priority,
        ticket_metadata=metadata or {}
    )
    
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return ticket


async def create_webhook_log(
    db: AsyncSession,
    webhook_type: str,
    request_id: Optional[str],
    request_payload: Optional[Dict[str, Any]],
    response_payload: Optional[Dict[str, Any]],
    status: str,
    conversation_id: Optional[str] = None,
    tokens_used: Optional[int] = None,
    error_message: Optional[str] = None
) -> WebhookLog:
    """Create a webhook log entry."""
    log = WebhookLog(
        webhook_type=webhook_type,
        request_id=request_id,
        conversation_id=conversation_id,
        request_payload=request_payload,
        response_payload=response_payload,
        tokens_used=tokens_used,
        status=status,
        error_message=error_message
    )
    
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log


async def get_requests_by_tenant(
    db: AsyncSession,
    tenant_id: str,
    limit: int = 50,
    offset: int = 0
) -> list[Request]:
    """Get all requests for a tenant."""
    result = await db.execute(
        select(Request)
        .where(Request.tenant_id == tenant_id)
        .order_by(Request.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def get_or_create_tenant(
    db: AsyncSession,
    tenant_id: str,
    phone_number: Optional[str] = None,
    email: Optional[str] = None,
    name: Optional[str] = None
) -> Tenant:
    """Get or create a tenant."""
    result = await db.execute(
        select(Tenant).where(Tenant.tenant_id == tenant_id)
    )
    tenant = result.scalar_one_or_none()
    
    if not tenant:
        tenant = Tenant(
            tenant_id=tenant_id,
            phone_number=phone_number,
            email=email,
            name=name
        )
        db.add(tenant)
        await db.commit()
        await db.refresh(tenant)
    else:
        # Update if new info provided
        if phone_number:
            tenant.phone_number = phone_number
        if email:
            tenant.email = email
        if name:
            tenant.name = name
        tenant.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(tenant)
    
    return tenant

