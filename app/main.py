"""FastAPI Server for Property Management Agent."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    # Startup
    logger.info("app", "Starting Property Management Agent API", {})
    yield
    # Shutdown
    logger.info("app", "Shutting down Property Management Agent API", {})


app = FastAPI(
    title="Property Management Agent API",
    description="LangGraph-based agent for processing tenant messages",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse()


@app.post("/run", response_model=AgentResponse)
async def run_agent(request: TenantRequest):
    """
    Process a tenant message through the agent workflow.
    
    Args:
        request: Tenant request with message
        
    Returns:
        Agent response with output, logs, state transitions, and final state
    """
    try:
        # Clear previous logs
        logger.clear_logs()
        
        logger.info(
            "api",
            f"Received request: {request.message[:50]}...",
            {"message_length": len(request.message)}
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
        
        logger.info(
            "api",
            "Request processed successfully",
            {
                "intent": final_state.intent,
                "retry_count": final_state.retry_count,
                "transitions": len(state_transitions)
            }
        )
        
        return AgentResponse(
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

