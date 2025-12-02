"""Logfire Integration Setup."""

import os
import logfire
from dotenv import load_dotenv

load_dotenv()

LOGFIRE_TOKEN = os.getenv("LOGFIRE_TOKEN")
ENABLE_LOGFIRE = os.getenv("ENABLE_LOGFIRE", "false").lower() == "true"


def setup_logfire():
    """Initialize Logfire if enabled."""
    if ENABLE_LOGFIRE and LOGFIRE_TOKEN:
        try:
            logfire.configure(token=LOGFIRE_TOKEN)
            logfire.info("Logfire initialized successfully")
            return True
        except Exception as e:
            print(f"Failed to initialize Logfire: {e}")
            return False
    return False


# Initialize on import if enabled
if ENABLE_LOGFIRE:
    setup_logfire()

