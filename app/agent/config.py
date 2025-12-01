"""Configuration for Agent Workflow."""

import os
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


# Retry Configuration
MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
BACKOFF_BASE: float = float(os.getenv("BACKOFF_BASE", "2.0"))
INITIAL_DELAY: float = float(os.getenv("INITIAL_DELAY", "1.0"))


# Intent Classification Keywords for Property Management
INTENT_KEYWORDS: Dict[str, List[str]] = {
    "booking": [
        "book", "booking", "reserve", "reservation", "schedule", "appointment",
        "available", "availability", "rent", "lease", "viewing", "tour"
    ],
    "maintenance": [
        "maintenance", "repair", "fix", "broken", "broken", "issue", "problem",
        "leak", "heating", "cooling", "plumbing", "electrical", "not working",
        "broken window", "door", "appliance", "urgent", "emergency"
    ],
    "ordering": [
        "order", "ordering", "replace", "replacement", "need", "buy", "purchase",
        "glass", "window", "door", "lock", "key", "supply", "supplies", "item"
    ]
}


def classify_intent_from_keywords(message: str) -> str:
    """
    Classify intent based on keyword matching.
    
    Args:
        message: Tenant message to classify
        
    Returns:
        Classified intent: "booking", "maintenance", "ordering", or "unknown"
    """
    message_lower = message.lower()
    
    # Count keyword matches for each intent
    scores: Dict[str, int] = {
        "booking": 0,
        "maintenance": 0,
        "ordering": 0
    }
    
    for intent, keywords in INTENT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in message_lower:
                scores[intent] += 1
    
    # Return intent with highest score, or "unknown" if no matches
    max_score = max(scores.values())
    if max_score == 0:
        return "unknown"
    
    return max(scores.items(), key=lambda x: x[1])[0]


def get_retry_delay(retry_count: int) -> float:
    """
    Calculate exponential backoff delay.
    
    Args:
        retry_count: Current retry attempt (0-indexed)
        
    Returns:
        Delay in seconds
    """
    return INITIAL_DELAY * (BACKOFF_BASE ** retry_count)


# LLM Configuration
USE_LLM: bool = os.getenv("USE_LLM", "false").lower() == "true"
LLM_MODEL: Optional[str] = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
LLM_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.0"))

