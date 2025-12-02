"""Node Implementations for LangGraph Workflow."""

import asyncio
import random
from typing import Dict, Any

from app.agent.config import classify_intent_from_keywords, MAX_RETRIES, USE_LLM
from app.agent.state import AgentState
from app.agent.llm_classifier import classify_intent_with_llm
from app.utils.logger import logger


async def classify_intent(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Classify the intent of the tenant message.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with classified intent
    """
    agent_state = AgentState(**state)
    agent_state.current_node = "classify_intent"
    agent_state.add_transition("start", "classify_intent")
    
    logger.info(
        "classify_intent",
        f"Classifying intent for message: {agent_state.message[:50]}...",
        {"message_length": len(agent_state.message), "using_llm": USE_LLM}
    )
    
    # Try LLM classification first if enabled
    intent = None
    if USE_LLM:
        intent = await classify_intent_with_llm(agent_state.message)
        if intent:
            logger.info(
                "classify_intent",
                f"Intent classified with LLM as: {intent}",
                {"intent": intent, "method": "llm"}
            )
    
    # Fallback to keyword-based classification
    if not intent:
        await asyncio.sleep(0.1)  # Simulate processing delay
        intent = classify_intent_from_keywords(agent_state.message)
        logger.info(
            "classify_intent",
            f"Intent classified with keywords as: {intent}",
            {"intent": intent, "method": "keywords"}
        )
    
    agent_state.intent = intent
    
    return agent_state.model_dump()


async def booking_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle booking requests.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with booking response
    """
    agent_state = AgentState(**state)
    agent_state.current_node = "booking_handler"
    agent_state.add_transition(state.get("current_node", "classify_intent"), "booking_handler")
    
    logger.info(
        "booking_handler",
        "Processing booking request",
        {"intent": agent_state.intent, "message": agent_state.message}
    )
    
    # Simulate booking processing
    await asyncio.sleep(random.uniform(0.5, 1.0))
    
    # Simulate availability check
    available = random.choice([True, False])
    
    if available:
        agent_state.output = (
            "Your booking request has been received and confirmed. "
            "We have availability for your requested dates. "
            "A confirmation email will be sent shortly."
        )
        agent_state.metadata["booking_status"] = "confirmed"
        agent_state.metadata["available"] = True
        
        logger.info(
            "booking_handler",
            "Booking confirmed",
            {"status": "confirmed"}
        )
    else:
        agent_state.output = (
            "Thank you for your booking request. "
            "Unfortunately, we don't have availability for your requested dates. "
            "Please contact us to discuss alternative options."
        )
        agent_state.metadata["booking_status"] = "unavailable"
        agent_state.metadata["available"] = False
        
        logger.warning(
            "booking_handler",
            "Booking unavailable",
            {"status": "unavailable"}
        )
    
    return agent_state.model_dump()


async def maintenance_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle maintenance requests.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with maintenance response
    """
    agent_state = AgentState(**state)
    agent_state.current_node = "maintenance_handler"
    agent_state.add_transition(state.get("current_node", "classify_intent"), "maintenance_handler")
    
    logger.info(
        "maintenance_handler",
        "Processing maintenance request",
        {"intent": agent_state.intent, "message": agent_state.message}
    )
    
    # Simulate maintenance ticket creation
    await asyncio.sleep(random.uniform(0.5, 1.5))
    
    # Determine priority based on keywords
    priority = "normal"
    if any(word in agent_state.message.lower() for word in ["urgent", "emergency", "broken", "leak"]):
        priority = "high"
    
    ticket_id = f"TICKET-{random.randint(1000, 9999)}"
    
    agent_state.output = (
        f"Your maintenance request has been logged (Ticket ID: {ticket_id}). "
        f"Priority: {priority.upper()}. "
        "Our maintenance team will contact you within 24 hours to schedule a visit."
    )
    agent_state.metadata["ticket_id"] = ticket_id
    agent_state.metadata["priority"] = priority
    
    logger.info(
        "maintenance_handler",
        f"Maintenance ticket created: {ticket_id}",
        {"ticket_id": ticket_id, "priority": priority}
    )
    
    return agent_state.model_dump()


async def ordering_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle ordering requests.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with ordering response
    """
    agent_state = AgentState(**state)
    agent_state.current_node = "ordering_handler"
    agent_state.add_transition(state.get("current_node", "classify_intent"), "ordering_handler")
    
    logger.info(
        "ordering_handler",
        "Processing ordering request",
        {"intent": agent_state.intent, "message": agent_state.message}
    )
    
    # Simulate order processing
    await asyncio.sleep(random.uniform(0.5, 1.0))
    
    # Extract item from message (simplified)
    item = "item"
    if "window" in agent_state.message.lower():
        item = "window glass"
    elif "door" in agent_state.message.lower():
        item = "door"
    elif "lock" in agent_state.message.lower():
        item = "lock"
    
    order_id = f"ORDER-{random.randint(10000, 99999)}"
    estimated_delivery = random.randint(3, 7)
    
    agent_state.output = (
        f"Your order for {item} has been placed (Order ID: {order_id}). "
        f"Estimated delivery: {estimated_delivery} business days. "
        "You will receive a confirmation email with tracking details."
    )
    agent_state.metadata["order_id"] = order_id
    agent_state.metadata["item"] = item
    agent_state.metadata["estimated_delivery"] = estimated_delivery
    
    logger.info(
        "ordering_handler",
        f"Order placed: {order_id}",
        {"order_id": order_id, "item": item}
    )
    
    return agent_state.model_dump()


async def unknown_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle unknown/unrecognized intents.
    Detects greetings and provides conversational responses for voice interactions.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with default response
    """
    agent_state = AgentState(**state)
    agent_state.current_node = "unknown_handler"
    agent_state.add_transition(state.get("current_node", "classify_intent"), "unknown_handler")
    
    message_lower = agent_state.message.lower().strip()
    
    # Detect greetings and conversational phrases
    greeting_keywords = ["hi", "hello", "hey", "good morning", "good afternoon", "good evening", "greetings"]
    acknowledgment_keywords = ["okay", "ok", "thanks", "thank you", "sure", "yes", "yeah", "alright"]
    is_greeting = any(keyword in message_lower for keyword in greeting_keywords)
    is_acknowledgment = any(keyword in message_lower for keyword in acknowledgment_keywords)
    
    logger.warning(
        "unknown_handler",
        "Unrecognized intent, using default handler",
        {
            "intent": agent_state.intent, 
            "message": agent_state.message,
            "is_greeting": is_greeting,
            "is_acknowledgment": is_acknowledgment
        }
    )
    
    # Simulate processing
    await asyncio.sleep(0.3)
    
    # Provide conversational responses based on message type
    if is_greeting:
        agent_state.output = (
            "Hello! I'm here to help you with property management requests. "
            "How can I assist you today? You can ask me about booking a viewing, "
            "reporting maintenance issues, or ordering supplies."
        )
    elif is_acknowledgment:
        agent_state.output = (
            "You're welcome! Is there anything else I can help you with? "
            "I can assist with bookings, maintenance requests, or ordering items."
        )
    else:
        # For other unrecognized messages, provide helpful guidance
        agent_state.output = (
            "I'm here to help with property management requests. "
            "You can ask me about booking a property viewing, reporting maintenance issues, "
            "or ordering supplies like replacement windows or doors. "
            "What would you like to do today?"
        )
    
    agent_state.metadata["handled_by"] = "unknown_handler"
    agent_state.metadata["message_type"] = "greeting" if is_greeting else ("acknowledgment" if is_acknowledgment else "general")
    
    return agent_state.model_dump()


async def error_handler(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle errors and retries with exponential backoff.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state after error handling
    """
    agent_state = AgentState(**state)
    agent_state.current_node = "error_handler"
    
    # Check if we need to retry
    if agent_state.retry_count < MAX_RETRIES and agent_state.error:
        agent_state.add_transition(state.get("current_node", "unknown"), "error_handler")
        
        from app.agent.config import get_retry_delay
        
        retry_delay = get_retry_delay(agent_state.retry_count)
        agent_state.retry_count += 1
        
        logger.warning(
            "error_handler",
            f"Retrying after error (attempt {agent_state.retry_count}/{MAX_RETRIES})",
            {
                "retry_count": agent_state.retry_count,
                "delay": retry_delay,
                "error": agent_state.error
            }
        )
        
        # Simulate exponential backoff
        await asyncio.sleep(retry_delay)
        
        # Clear error for retry
        agent_state.error = None
        agent_state.metadata["last_retry_at"] = agent_state.history[-1].timestamp.isoformat() if agent_state.history else None
    else:
        if agent_state.retry_count >= MAX_RETRIES:
            logger.error(
                "error_handler",
                f"Max retries ({MAX_RETRIES}) exceeded",
                {"retry_count": agent_state.retry_count, "error": agent_state.error}
            )
            agent_state.output = (
                "We encountered an error processing your request. "
                "Please try again later or contact support directly."
            )
        else:
            # No error to handle
            logger.info(
                "error_handler",
                "No errors to handle",
                {}
            )
    
    return agent_state.model_dump()

