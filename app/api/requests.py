"""Request Status Tracking API Endpoints."""

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import datetime

from app.db.crud import get_request, get_requests_by_tenant
from app.db.database import get_db
from app.models.schemas import RequestStatusResponse

router = APIRouter(prefix="/requests", tags=["requests"])


@router.get("/{request_id}", response_model=RequestStatusResponse)
async def get_request_status(
    request_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get request status by request_id.
    
    Args:
        request_id: Unique request identifier
        db: Database session
        
    Returns:
        Request status and details
    """
    request = await get_request(db, request_id)
    
    if not request:
        raise HTTPException(
            status_code=404,
            detail=f"Request {request_id} not found"
        )
    
    return RequestStatusResponse(
        request_id=request.request_id,
        tenant_id=request.tenant_id,
        message=request.message,
        intent=request.intent,
        status=request.status,
        output=request.output,
        metadata=request.request_metadata or {},
        created_at=request.created_at,
        updated_at=request.updated_at
    )


@router.get("", response_model=List[RequestStatusResponse])
async def list_requests(
    tenant_id: Optional[str] = Query(None, description="Filter by tenant ID"),
    intent: Optional[str] = Query(None, description="Filter by intent"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: AsyncSession = Depends(get_db)
):
    """
    List requests with optional filters.
    
    Args:
        tenant_id: Filter by tenant ID
        intent: Filter by intent (booking, maintenance, ordering, unknown)
        status: Filter by status (pending, processing, completed, failed)
        limit: Maximum number of results
        offset: Number of results to skip
        db: Database session
        
    Returns:
        List of requests matching filters
    """
    from app.db.models import Request
    from sqlalchemy import select, and_
    
    query = select(Request)
    conditions = []
    
    if tenant_id:
        conditions.append(Request.tenant_id == tenant_id)
    if intent:
        conditions.append(Request.intent == intent)
    if status:
        conditions.append(Request.status == status)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    query = query.order_by(Request.created_at.desc()).limit(limit).offset(offset)
    
    result = await db.execute(query)
    requests = result.scalars().all()
    
    return [
        RequestStatusResponse(
            request_id=req.request_id,
            tenant_id=req.tenant_id,
            message=req.message,
            intent=req.intent,
            status=req.status,
            output=req.output,
            metadata=req.request_metadata or {},
            created_at=req.created_at,
            updated_at=req.updated_at
        )
        for req in requests
    ]

