"""FastAPI Server for Property Management Agent."""

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schemas import (
    TenantRequest,
    AgentResponse,
    HealthResponse,
    ErrorResponse,
    LogEntry,
    StateTransitionResponse,
    AgentStateResponse
)
from app.agent.workflow import run_workflow
from app.agent.state import AgentState, StateTransition
from app.utils.logger import logger
from app.db.database import init_db, get_db
from app.db.crud import create_request, update_request_status, get_or_create_tenant
from app.webhooks.vapi_llm import router as vapi_llm_router
from app.api.requests import router as requests_router
from app.integrations.logfire_setup import setup_logfire


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    # Startup
    logger.info("app", "Starting Property Management Agent API", {})
    
    # Log file location
    log_file_path = getattr(logger, 'log_file_path', 'Not configured')
    logger.info("app", f"Logs are being written to: {log_file_path}", {"log_file": str(log_file_path)})
    
    # Initialize Logfire
    try:
        if setup_logfire():
            logger.info("app", "Logfire initialized successfully", {})
    except Exception as e:
        logger.warning("app", f"Logfire initialization warning: {str(e)}", {"error": str(e)})
    
    # Initialize database
    try:
        await init_db()
        logger.info("app", "Database initialized successfully", {})
    except Exception as e:
        logger.error("app", f"Database initialization error: {str(e)}", {"error": str(e)})
    
    yield
    
    # Shutdown
    logger.info("app", "Shutting down Property Management Agent API", {})


app = FastAPI(
    title="Property Management Agent API",
    description="LangGraph-based agent for processing tenant messages",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware to allow requests from ngrok and Vapi
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (for development with ngrok)
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
)

# Include routers
app.include_router(vapi_llm_router)
app.include_router(requests_router)

# Also add direct endpoints for Vapi compatibility
# Vapi expects OpenAI format: /v1/chat/completions (standard) or /chat/completions (alternative)
from app.webhooks.vapi_llm import vapi_llm_webhook
from fastapi import Request
from app.models.vapi_schemas import OpenAIRequest

# Create wrapper functions to register directly on app (not router)
# These use FastAPI's automatic Pydantic validation
@app.post("/v1/chat/completions")
async def vapi_v1_endpoint(
    openai_request: OpenAIRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db)
):
    """OpenAI standard format endpoint for Vapi."""
    return await vapi_llm_webhook(openai_request, http_request, db)

@app.post("/chat/completions")
async def vapi_direct_endpoint(
    openai_request: OpenAIRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Alternative format endpoint for Vapi."""
    return await vapi_llm_webhook(openai_request, http_request, db)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse()


@app.post("/run", response_model=AgentResponse)
async def run_agent(
    request: TenantRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Process a tenant message through the agent workflow.
    
    Args:
        request: Tenant request with message and optional tenant_id
        db: Database session
        
    Returns:
        Agent response with output, logs, state transitions, and final state
    """
    try:
        # Clear previous logs
        logger.clear_logs()
        
        # Get or create tenant if tenant_id provided
        tenant = None
        if request.tenant_id:
            try:
                tenant = await get_or_create_tenant(db, request.tenant_id)
            except Exception as e:
                logger.warning(
                    "api",
                    f"Failed to get/create tenant: {str(e)}",
                    {"tenant_id": request.tenant_id}
                )
        
        logger.info(
            "api",
            f"Received request: {request.message[:50]}...",
            {
                "message_length": len(request.message),
                "tenant_id": request.tenant_id
            }
        )
        
        # Create request record in database
        db_request = None
        try:
            db_request = await create_request(
                db=db,
                tenant_id=request.tenant_id,
                message=request.message,
                intent="unknown",  # Will be updated after classification
                status="processing"
            )
            logger.info(
                "api",
                f"Created request record: {db_request.request_id}",
                {"request_id": db_request.request_id}
            )
        except Exception as e:
            logger.warning(
                "api",
                f"Failed to create request record: {str(e)}",
                {"error": str(e)}
            )
        
        # Run workflow
        final_state_dict = await run_workflow(request.message)
        
        # Validate final state
        try:
            final_state = AgentState(**final_state_dict)
        except Exception as e:
            logger.error(
                "api",
                f"State validation error: {str(e)}",
                {"error": str(e), "state": final_state_dict}
            )
            raise HTTPException(
                status_code=500,
                detail=f"Invalid state returned from workflow: {str(e)}"
            )
        
        # Update request in database
        if db_request:
            try:
                await update_request_status(
                    db=db,
                    request_id=db_request.request_id,
                    status="completed",
                    output=final_state.output,
                    metadata={
                        "intent": final_state.intent,
                        "retry_count": final_state.retry_count,
                        "current_node": final_state.current_node,
                        **final_state.metadata
                    }
                )
            except Exception as e:
                logger.warning(
                    "api",
                    f"Failed to update request status: {str(e)}",
                    {"request_id": db_request.request_id}
                )
        
        # Send Make.com webhook for maintenance/ordering requests (async, don't block response)
        if final_state.intent in ["maintenance", "ordering"]:
            try:
                from app.integrations.make import send_make_webhook, create_make_payload
                
                make_payload = create_make_payload(
                    request_id=db_request.request_id if db_request else "unknown",
                    intent=final_state.intent,
                    message=request.message,
                    output=final_state.output or "",
                    ticket_id=final_state.metadata.get("ticket_id") or final_state.metadata.get("order_id"),
                    priority=final_state.metadata.get("priority"),
                    tenant_id=request.tenant_id,
                    metadata=final_state.metadata
                )
                
                # Send webhook asynchronously (fire and forget - don't await)
                import asyncio
                asyncio.create_task(
                    send_make_webhook(
                        make_payload, 
                        db_request.request_id if db_request else None, 
                        db
                    )
                )
                
                logger.info(
                    "api",
                    f"Triggered Make.com webhook for {final_state.intent} request",
                    {"request_id": db_request.request_id if db_request else None, "intent": final_state.intent}
                )
            except Exception as e:
                logger.warning(
                    "api",
                    f"Failed to send Make.com webhook: {str(e)}",
                    {"error": str(e)}
                )
        
        # Get logs
        log_entries = logger.get_logs()
        
        # Convert state transitions
        state_transitions = [
            StateTransitionResponse(
                timestamp=transition.timestamp,
                from_node=transition.from_node,
                to_node=transition.to_node,
                state_snapshot=transition.state_snapshot
            )
            for transition in final_state.history
        ]
        
        # Create final state response
        final_state_response = AgentStateResponse(
            message=final_state.message,
            intent=final_state.intent,
            current_node=final_state.current_node,
            output=final_state.output or "No output generated",
            retry_count=final_state.retry_count,
            error=final_state.error,
            metadata=final_state.metadata
        )
        
        # Ensure output is not None
        output = final_state.output or "Request processed successfully."
        
        # Get request_id for response
        request_id = db_request.request_id if db_request else "unknown"
        
        logger.info(
            "api",
            "Request processed successfully",
            {
                "request_id": request_id,
                "intent": final_state.intent,
                "retry_count": final_state.retry_count,
                "transitions": len(state_transitions)
            }
        )
        
        return AgentResponse(
            request_id=request_id,
            output=output,
            logs=log_entries,
            state_transitions=state_transitions,
            final_state=final_state_response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "api",
            f"Error processing request: {str(e)}",
            {"error": str(e), "error_type": type(e).__name__}
        )
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(
        "api",
        f"Unhandled exception: {str(exc)}",
        {"error": str(exc), "error_type": type(exc).__name__}
    )
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc)
        ).model_dump()
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

