"""Make.com Webhook Integration.

Note: This module sends webhooks to Make.com when maintenance/ordering requests are processed.
The Make.com flow will be configured separately - this code just sends the webhook payload.
"""

import os
import httpx
from typing import Dict, Any, Optional
from app.utils.logger import logger
from app.db.crud import create_webhook_log
from sqlalchemy.ext.asyncio import AsyncSession

# Make.com configuration
MAKE_WEBHOOK_URL = os.getenv("MAKE_WEBHOOK_URL")
MAKE_API_KEY = os.getenv("MAKE_API_KEY")


async def send_make_webhook(
    payload: Dict[str, Any],
    request_id: Optional[str] = None,
    db: Optional[AsyncSession] = None
) -> Dict[str, Any]:
    """
    Send webhook to Make.com.
    
    Args:
        payload: Webhook payload to send
        request_id: Optional request ID for tracking
        db: Optional database session for logging
        
    Returns:
        Response from Make.com
    """
    if not MAKE_WEBHOOK_URL:
        logger.warning(
            "make_webhook",
            "Make.com webhook URL not configured",
            {}
        )
        return {"error": "Make.com webhook URL not configured"}
    
    try:
        # Prepare headers
        headers = {
            "Content-Type": "application/json"
        }
        if MAKE_API_KEY:
            headers["Authorization"] = f"Bearer {MAKE_API_KEY}"
        
        # Send webhook
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                MAKE_WEBHOOK_URL,
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            
            result = {
                "status_code": response.status_code,
                "response": response.json() if response.content else {}
            }
            
            # Log to database if session provided
            if db:
                try:
                    await create_webhook_log(
                        db=db,
                        webhook_type="make",
                        request_id=request_id,
                        request_payload=payload,
                        response_payload=result,
                        status="success"
                    )
                except Exception as db_error:
                    logger.warning(
                        "make_webhook",
                        f"Failed to log webhook: {str(db_error)}",
                        {}
                    )
            
            logger.info(
                "make_webhook",
                f"Webhook sent successfully to Make.com",
                {
                    "request_id": request_id,
                    "status_code": response.status_code
                }
            )
            
            return result
            
    except httpx.HTTPError as e:
        error_msg = str(e)
        logger.error(
            "make_webhook",
            f"Failed to send webhook to Make.com: {error_msg}",
            {
                "request_id": request_id,
                "error": error_msg
            }
        )
        
        # Log error to database
        if db:
            try:
                await create_webhook_log(
                    db=db,
                    webhook_type="make",
                    request_id=request_id,
                    request_payload=payload,
                    response_payload={"error": error_msg},
                    status="error",
                    error_message=error_msg
                )
            except:
                pass
        
        return {"error": error_msg, "status_code": None}
    
    except Exception as e:
        error_msg = str(e)
        logger.error(
            "make_webhook",
            f"Unexpected error sending webhook: {error_msg}",
            {
                "request_id": request_id,
                "error": error_msg,
                "error_type": type(e).__name__
            }
        )
        return {"error": error_msg}


def create_make_payload(
    request_id: str,
    intent: str,
    message: str,
    output: str,
    ticket_id: Optional[str] = None,
    priority: Optional[str] = None,
    tenant_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create payload for Make.com webhook.
    
    Args:
        request_id: Request identifier
        intent: Classified intent
        message: Original tenant message
        output: Agent response
        ticket_id: Optional ticket ID (for maintenance/ordering)
        priority: Optional priority level
        tenant_id: Optional tenant identifier
        metadata: Additional metadata
        
    Returns:
        Formatted payload for Make.com
    """
    payload = {
        "request_id": request_id,
        "intent": intent,
        "message": message,
        "output": output,
        "timestamp": None  # Will be set by Make.com
    }
    
    if ticket_id:
        payload["ticket_id"] = ticket_id
    if priority:
        payload["priority"] = priority
    if tenant_id:
        payload["tenant_id"] = tenant_id
    if metadata:
        payload["metadata"] = metadata
    
    return payload

