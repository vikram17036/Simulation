# Property Management Agent - LangGraph Workflow

A LangGraph-based agent workflow that processes tenant messages for property managers, routing requests through intent-based nodes (booking, maintenance, ordering) with simulated processing, retries, and comprehensive logging.

## Features

- **Intent Classification**: Keyword-based classification for property management requests (booking, maintenance, ordering)
- **LangGraph Workflow**: State-based workflow with conditional routing
- **Pydantic Validation**: Comprehensive validation throughout (state, API requests/responses, logs)
- **Retry Logic**: Exponential backoff (configurable) with max 3 retries
- **Structured Logging**: JSON logs with timestamps and context using Pydantic models
- **State Tracking**: Complete history of state transitions
- **FastAPI Server**: RESTful API with proper error handling

## Project Structure

```
Simulation/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI server
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── workflow.py         # LangGraph workflow definition
│   │   ├── nodes.py            # Node implementations (classify, handlers)
│   │   ├── state.py            # Pydantic state models
│   │   └── config.py           # Configuration (retries, backoff, etc.)
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py          # Pydantic models for API validation
│   └── utils/
│       ├── __init__.py
│       └── logger.py           # Structured logging setup
├── requirements.txt
└── README.md
```

## Installation

1. **Clone the repository** (if applicable) or navigate to the project directory

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

## Configuration

The agent can be configured via environment variables. Create a `.env` file in the root directory (see `.env.example`):

### Retry Configuration
- `MAX_RETRIES`: Maximum number of retry attempts (default: 3)
- `BACKOFF_BASE`: Base for exponential backoff calculation (default: 2.0)
- `INITIAL_DELAY`: Initial delay in seconds for retries (default: 1.0)

### LLM Configuration (Optional)
- `USE_LLM`: Enable LLM-based intent classification (default: false)
- `LLM_MODEL`: LLM model to use (default: gpt-3.5-turbo)
- `LLM_TEMPERATURE`: Temperature for LLM (default: 0.0)
- `OPENAI_API_KEY` or `LLM_API_KEY`: Your LLM API key

**Example `.env` file:**
```bash
MAX_RETRIES=3
BACKOFF_BASE=2.0
INITIAL_DELAY=1.0

# Enable LLM for better intent classification
USE_LLM=true
LLM_MODEL=gpt-3.5-turbo
OPENAI_API_KEY=your_api_key_here
```

**Setup:**
1. Copy `env.template` to `.env`: `cp env.template .env` (or manually create `.env`)
2. Edit `.env` and replace placeholder values with your actual configuration
3. For LLM usage, set `USE_LLM=true` and add your `OPENAI_API_KEY`
4. For keyword-based classification (default), leave `USE_LLM=false` or don't set it

**Note:** If `USE_LLM=false` or no API key is provided, the system will automatically fallback to keyword-based classification.

## Running the Server

### Option 1: Docker (Recommended)

**Using Docker Compose:**
```bash
# Build and start the container
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the container
docker-compose down
```

**Using Docker directly:**
```bash
# Build the image
docker build -t property-management-agent .

# Run the container
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  --env-file .env \
  --name property-agent \
  property-management-agent
```

**Environment Variables:**
- Copy `env.template` to `.env` and configure
- Or pass via `--env-file .env` in docker run
- Or set in `docker-compose.yml` environment section

### Option 2: Local Development

Start the FastAPI server:

```bash
python -m app.main
```

Or using uvicorn directly:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The server will be available at `http://localhost:8000`

## API Documentation

Once the server is running, you can access:
- **Interactive API docs**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## API Endpoints

### POST `/run`

Process a tenant message through the agent workflow.

**Request Body**:
```json
{
  "message": "I need to book a viewing for apartment 3B"
}
```

**Response**:
```json
{
  "output": "Your booking request has been received and confirmed...",
  "logs": [
    {
      "timestamp": "2024-01-01T12:00:00",
      "level": "INFO",
      "node": "classify_intent",
      "message": "Classifying intent for message: I need to book...",
      "data": {"message_length": 45}
    }
  ],
  "state_transitions": [
    {
      "timestamp": "2024-01-01T12:00:00",
      "from_node": "start",
      "to_node": "classify_intent",
      "state_snapshot": {
        "intent": "booking",
        "retry_count": 0,
        "current_node": "classify_intent",
        "has_error": false
      }
    }
  ],
  "final_state": {
    "message": "I need to book a viewing for apartment 3B",
    "intent": "booking",
    "current_node": "booking_handler",
    "output": "Your booking request has been received...",
    "retry_count": 0,
    "error": null,
    "metadata": {
      "booking_status": "confirmed",
      "available": true
    }
  }
}
```

### GET `/health`

Health check endpoint.

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00",
  "version": "1.0.0"
}
```

## Intent Classification

The agent supports two classification methods:

### 1. LLM-Based Classification (Optional)
When `USE_LLM=true` and an API key is provided, the agent uses an LLM for more accurate intent classification. This can better understand context and handle variations in language.

### 2. Keyword-Based Classification (Default)
If LLM is not enabled, the agent uses keyword matching. The agent classifies messages into three main intents:

### Booking
Keywords: `book`, `booking`, `reserve`, `reservation`, `schedule`, `appointment`, `available`, `availability`, `rent`, `lease`, `viewing`, `tour`

### Maintenance
Keywords: `maintenance`, `repair`, `fix`, `broken`, `issue`, `problem`, `leak`, `heating`, `cooling`, `plumbing`, `electrical`, `not working`, `broken window`, `door`, `appliance`, `urgent`, `emergency`

### Ordering
Keywords: `order`, `ordering`, `replace`, `replacement`, `need`, `buy`, `purchase`, `glass`, `window`, `door`, `lock`, `key`, `supply`, `supplies`, `item`

## Example Usage

### Booking Request
```bash
curl -X POST "http://localhost:8000/run" \
  -H "Content-Type: application/json" \
  -d '{"message": "I would like to schedule a viewing for next week"}'
```

### Maintenance Request
```bash
curl -X POST "http://localhost:8000/run" \
  -H "Content-Type: application/json" \
  -d '{"message": "The heating is not working in my apartment, urgent repair needed"}'
```

### Ordering Request
```bash
curl -X POST "http://localhost:8000/run" \
  -H "Content-Type: application/json" \
  -d '{"message": "I need to order replacement glass for a broken window"}'
```

## Workflow Architecture

The LangGraph workflow follows this structure:

1. **Start** → `classify_intent`
2. **classify_intent** → Routes based on intent:
   - `booking_handler` (for booking requests)
   - `maintenance_handler` (for maintenance requests)
   - `ordering_handler` (for ordering requests)
   - `unknown_handler` (for unrecognized intents)
3. **Handler nodes** → Check for errors:
   - If error and retries available → `error_handler`
   - Otherwise → `END`
4. **error_handler** → `END` (after retry logic)

## State Management

The agent maintains state using Pydantic models with the following fields:

- `message`: Original tenant message
- `intent`: Classified intent (booking/maintenance/ordering/unknown)
- `current_node`: Current processing node
- `output`: Final response message
- `history`: List of state transitions with timestamps
- `retry_count`: Current retry attempts (0-3)
- `error`: Error message if any
- `metadata`: Additional context (ticket IDs, order IDs, etc.)

## Logging

The agent uses structured JSON logging with the following information:

- Timestamp
- Log level (INFO, WARNING, ERROR, DEBUG)
- Node name
- Message
- Additional data (context-specific)

Logs are output to stdout in JSON format and also included in the API response.

## Error Handling

- **Validation Errors**: Pydantic validates all inputs and outputs
- **Retry Logic**: Exponential backoff with configurable max retries
- **API Errors**: Proper HTTP status codes with error response models

## Development

### Code Structure

- **State Management**: `app/agent/state.py` - Pydantic models for state
- **Configuration**: `app/agent/config.py` - Retry settings and intent keywords
- **Nodes**: `app/agent/nodes.py` - Individual node implementations
- **Workflow**: `app/agent/workflow.py` - LangGraph workflow definition
- **API Models**: `app/models/schemas.py` - Pydantic models for API
- **Logging**: `app/utils/logger.py` - Structured logging
- **Server**: `app/main.py` - FastAPI application

### Adding New Intents

1. Add keywords to `INTENT_KEYWORDS` in `app/agent/config.py`
2. Create a new handler function in `app/agent/nodes.py`
3. Add the handler node to the workflow in `app/agent/workflow.py`
4. Update the routing logic in `route_by_intent()`
5. If using LLM, update the prompt in `app/agent/llm_classifier.py`

### Using LLM for Intent Classification

1. Get an OpenAI API key (or configure another LLM provider)
2. Create a `.env` file with:
   ```
   USE_LLM=true
   OPENAI_API_KEY=your_key_here
   ```
3. The system will automatically use LLM for classification and fallback to keywords if LLM fails

## Testing

### Automated Test Suite

Run the comprehensive test suite:

```bash
python test_api.py
```

This will run all test cases including:
- Health check endpoint
- All intent types (booking, maintenance, ordering, unknown)
- State transitions tracking
- Logging structure
- Input validation (empty messages, whitespace, missing fields)
- Response structure validation

### Manual Testing Examples

See `test_examples.json` for a collection of test cases with expected results.

### Quick Test Commands

**Health Check:**
```bash
curl http://localhost:8000/health
```

**Booking Request:**
```bash
curl -X POST "http://localhost:8000/run" -H "Content-Type: application/json" -d "{\"message\": \"I need to book a viewing for apartment 3B\"}"
```

**Maintenance Request:**
```bash
curl -X POST "http://localhost:8000/run" -H "Content-Type: application/json" -d "{\"message\": \"The heating is broken, urgent repair needed\"}"
```

**Ordering Request:**
```bash
curl -X POST "http://localhost:8000/run" -H "Content-Type: application/json" -d "{\"message\": \"I need to order replacement glass for a broken window\"}"
```

## License

This project is provided as-is for demonstration purposes.

