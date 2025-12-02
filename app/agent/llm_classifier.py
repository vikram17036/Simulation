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
            
            prompt = f"""You are an expert intent classifier for a property management system. Your task is to accurately classify tenant messages into the correct category.

## Categories:
1. **booking**: Requests for viewing apartments, reserving units, scheduling appointments, checking availability, tours, rentals, leases
2. **maintenance**: Requests for repairs, fixes, broken items, issues with heating/cooling/plumbing/electrical, leaks, urgent problems
3. **ordering**: Requests to order, buy, purchase, or replace items like windows, doors, locks, glass, supplies, materials
4. **unknown**: Messages that don't clearly fit any of the above categories

## Classification Process (Chain of Thought):
Step 1: Read the message carefully
Step 2: Identify key words and phrases
Step 3: Determine the primary intent
Step 4: Match to the most appropriate category
Step 5: Return the category name

## Few-Shot Examples:

Example 1:
Message: "I need to book a viewing for apartment 3B next week"
Analysis: Contains "book" and "viewing" - clearly a booking request
Intent: booking

Example 2:
Message: "The heating is broken and not working, urgent repair needed"
Analysis: Contains "broken", "heating", "repair", "urgent" - maintenance issue
Intent: maintenance

Example 3:
Message: "I need to order replacement glass for a broken window"
Analysis: Contains "order", "replacement", "glass", "window" - ordering request
Intent: ordering

Example 4:
Message: "Can I schedule a tour of the property?"
Analysis: Contains "schedule" and "tour" - booking/viewing request
Intent: booking

Example 5:
Message: "The sink is leaking water everywhere, please fix it"
Analysis: Contains "leaking", "fix" - maintenance issue
Intent: maintenance

Example 6:
Message: "I want to buy a new door lock for my apartment"
Analysis: Contains "buy", "door lock" - ordering request
Intent: ordering

Example 7:
Message: "Hello, how are you?"
Analysis: No clear intent related to property management
Intent: unknown

## Current Message to Classify:
Message: "{message}"

## Your Response:
Follow the chain of thought process above, then respond with ONLY one word: booking, maintenance, ordering, or unknown"""

            system_message = """You are an expert intent classifier for a property management system. 
Your role is to accurately classify tenant messages using chain-of-thought reasoning and few-shot learning.

Key principles:
- Analyze the message carefully before classifying
- Consider context and intent, not just keywords
- Use the provided examples as guidance
- Be precise and consistent in your classifications
- Respond with ONLY one word: booking, maintenance, ordering, or unknown"""

            response = await client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": prompt}
                ],
                temperature=LLM_TEMPERATURE,
                max_tokens=50  # Increased to allow for reasoning if needed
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
                    ("system", """You are an expert intent classifier for a property management system. Use chain-of-thought reasoning and few-shot examples to classify messages accurately.

Categories:
1. booking: viewing, reserving, scheduling, availability, tours, rentals
2. maintenance: repairs, fixes, broken items, issues, leaks, urgent problems
3. ordering: order, buy, purchase, replace items, supplies
4. unknown: unclear or unrelated messages

Few-shot examples:
- "I need to book a viewing" → booking
- "The heating is broken" → maintenance
- "I want to order a window" → ordering
- "Hello, how are you?" → unknown

Always think step-by-step, then respond with only one word."""),
                    ("human", """Classify this property management message using chain-of-thought reasoning:

Message: "{message}"

Step 1: Identify key words
Step 2: Determine primary intent
Step 3: Match to category
Step 4: Return category name

Respond with ONLY one word: booking, maintenance, ordering, or unknown.""")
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

