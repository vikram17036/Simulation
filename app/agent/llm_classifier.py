"""LLM-based Intent Classification."""

from typing import Optional
from app.agent.config import USE_LLM, LLM_API_KEY, LLM_MODEL, LLM_TEMPERATURE
from app.utils.logger import logger


async def classify_intent_with_llm(message: str) -> str:
    """
    Classify intent using LLM for better accuracy.
    
    Args:
        message: Tenant message to classify
        
    Returns:
        Classified intent: "booking", "maintenance", "ordering", or "unknown"
    """
    if not USE_LLM or not LLM_API_KEY:
        return None  # Signal to fallback to keyword-based
    
    try:
        # Try to use OpenAI
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=LLM_API_KEY)
            
            prompt = f"""You are an intent classifier for a property management system. 
Classify the following tenant message into one of these categories:
- booking: Requests for viewing, reserving, scheduling appointments, checking availability
- maintenance: Requests for repairs, fixes, issues with heating/cooling/plumbing/electrical, broken items
- ordering: Requests to order, buy, purchase, or replace items like windows, doors, locks, supplies

Message: "{message}"

Respond with ONLY one word: booking, maintenance, ordering, or unknown if it doesn't fit any category."""

            response = await client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": "You are a precise intent classifier. Respond with only one word."},
                    {"role": "user", "content": prompt}
                ],
                temperature=LLM_TEMPERATURE,
                max_tokens=10
            )
            
            intent = response.choices[0].message.content.strip().lower()
            
            # Validate intent
            valid_intents = ["booking", "maintenance", "ordering", "unknown"]
            if intent in valid_intents:
                return intent
            return "unknown"
            
        except ImportError:
            # Try LangChain if OpenAI not available
            try:
                from langchain_openai import ChatOpenAI
                from langchain.prompts import ChatPromptTemplate
                
                llm = ChatOpenAI(
                    model=LLM_MODEL,
                    api_key=LLM_API_KEY,
                    temperature=LLM_TEMPERATURE
                )
                
                prompt = ChatPromptTemplate.from_messages([
                    ("system", "You are a precise intent classifier. Respond with only one word: booking, maintenance, ordering, or unknown."),
                    ("human", """Classify this property management message: "{message}"
                    
Categories:
- booking: viewing, reserving, scheduling, availability
- maintenance: repairs, fixes, broken items, issues
- ordering: order, buy, purchase, replace items

Respond with ONLY one word.""")
                ])
                
                chain = prompt | llm
                response = await chain.ainvoke({"message": message})
                intent = response.content.strip().lower()
                
                valid_intents = ["booking", "maintenance", "ordering", "unknown"]
                return intent if intent in valid_intents else "unknown"
                
            except ImportError:
                return None  # Fallback to keyword-based
                
    except Exception as e:
        # Log error but don't fail - fallback to keyword-based
        logger.warning(
            "llm_classifier",
            f"LLM classification error, falling back to keywords: {str(e)}",
            {"error": str(e), "error_type": type(e).__name__}
        )
        return None
    
    return None

