# API Reference - Rocscience Geotechnical AI Agent

## 🔗 Base URL

```
http://localhost:8000
```

## 🔐 Authentication

The API supports two authentication methods:

### API Key (Recommended)
```http
X-API-Key: your-api-key-here
```

### JWT Token  
```http
Authorization: Bearer your-jwt-token
```

## 📡 API Endpoints

### Agent Endpoints

#### Create Chat Session
Creates a new conversation session.

```http
POST /api/agent/sessions
```

**Request Body:**
```json
{
  "user_id": "string"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Session created successfully",
  "data": {
    "session_id": "session-uuid-here",
    "user_id": "string",
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

#### Chat with AI Agent
Send a message to the AI agent within a session.

```http
POST /api/agent/chat
```

**Request Body:**
```json
{
  "session_id": "string",
  "message": "string",
  "include_rag": true,
  "context": "optional additional context"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Response generated successfully", 
  "data": {
    "response": "AI agent response text",
    "session_id": "string",
    "tool_calls": [
      {
        "tool": "settlement_calculator",
        "parameters": {"load": 1000, "young_modulus": 50000},
        "result": {"settlement_mm": 20.0}
      }
    ],
    "rag_context": ["Retrieved document snippets..."],
    "confidence": 0.95
  }
}
```

#### Get Session History
Retrieve conversation history for a session.

```http
GET /api/agent/sessions/{session_id}/history
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "session_id": "string",
    "messages": [
      {
        "timestamp": "2024-01-15T10:30:00Z",
        "role": "user",
        "content": "Calculate settlement for 500 kN load"
      },
      {
        "timestamp": "2024-01-15T10:30:05Z", 
        "role": "assistant",
        "content": "Settlement calculation result...",
        "tool_calls": [...]
      }
    ]
  }
}
```

#### List Available Tools
Get information about available calculation tools.

```http
GET /api/agent/tools
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "tools": [
      {
        "name": "settlement_calculator",
        "description": "Calculate immediate settlement using elastic theory",
        "parameters": {
          "load": {"type": "float", "description": "Applied load in kN"},
          "young_modulus": {"type": "float", "description": "Young's modulus in kPa"}
        }
      },
      {
        "name": "bearing_capacity_calculator",
        "description": "Calculate ultimate bearing capacity using Terzaghi method",
        "parameters": {
          "footing_diameter": {"type": "float", "description": "Footing diameter in m"},
          "unit_weight": {"type": "float", "description": "Soil unit weight in kN/m³"},
          "footing_depth": {"type": "float", "description": "Footing depth in m"},
          "friction_angle": {"type": "float", "description": "Friction angle in degrees"}
        }
      }
    ]
  }
}
```

#### Delete Session
Delete a conversation session and its history.

```http
DELETE /api/agent/sessions/{session_id}
```

**Response:**
```json
{
  "status": "success",
  "message": "Session deleted successfully"
}
```

### Authentication Endpoints

#### Create User
Create a new user account (admin only).

```http
POST /api/auth/users
```

**Request Body:**
```json
{
  "user_id": "string",
  "email": "user@example.com",
  "permissions": ["chat", "calculations"]
}
```

#### Generate API Key
Create a new API key for authenticated user.

```http
POST /api/auth/api-keys
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "api_key": "generated-api-key",
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

#### Get Current User
Get information about the currently authenticated user.

```http
GET /api/auth/me
```

**Response:**
```json
{
  "status": "success", 
  "data": {
    "user_id": "string",
    "email": "user@example.com", 
    "permissions": ["chat", "calculations"],
    "is_active": true,
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

### Calculation Endpoints

#### Settlement Calculator
Direct access to settlement calculation tool.

```http
POST /api/calculations/settlement
```

**Request Body:**
```json
{
  "load": 1000.0,
  "young_modulus": 50000.0,
  "description": "Optional description"
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "settlement_mm": 20.0,
    "calculation_details": {
      "load_kn": 1000.0,
      "youngs_modulus_kpa": 50000.0,
      "formula": "settlement = load / youngs_modulus"
    }
  }
}
```

#### Bearing Capacity Calculator
Direct access to bearing capacity calculation tool.

```http
POST /api/calculations/bearing-capacity
```

**Request Body:**
```json
{
  "footing_diameter": 2.0,
  "unit_weight": 18.0,
  "footing_depth": 1.5,
  "friction_angle": 30.0,
  "description": "Optional description"
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "ultimate_bearing_capacity_kpa": 1247.3,
    "bearing_capacity_factors": {
      "nq": 18.4,
      "nr": 15.7
    },
    "calculation_details": {
      "footing_diameter_m": 2.0,
      "unit_weight_knm3": 18.0,
      "footing_depth_m": 1.5,
      "friction_angle_deg": 30.0
    }
  }
}
```

### RAG (Retrieval) Endpoints  

#### RAG Query
Search documents and generate AI response.

```http
POST /api/rag/query
```

**Request Body:**
```json
{
  "question": "What is CPT analysis in Settle3?",
  "top_k": 5,
  "rerank": true
}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "answer": "Generated AI response based on retrieved documents",
    "sources": [
      {
        "content": "Document snippet...",
        "metadata": {"source": "settle3_manual.pdf", "page": 45},
        "relevance_score": 0.92
      }
    ]
  }
}
```

#### Document Search
Search documents without AI generation.

```http
POST /api/rag/search
```

**Request Body:**
```json
{
  "query": "settlement analysis",
  "top_k": 10,
  "threshold": 0.7
}
```

#### Reset Vector Database
Reset the vector database by deleting and recreating the collection.

⚠️ **WARNING**: This operation is destructive and cannot be undone. All previously ingested documents will be lost.

```http
POST /api/rag/vectordb/reset
```

**Request Body:** None

**Response:**
```json
{
  "message": "Vector database reset completed",
  "details": {
    "status": "success",
    "collection_name": "rocscience_docs",
    "actions": [
      "deleted_existing_collection",
      "created_new_collection",
      "reinitialized_retriever"
    ],
    "collection_info": {
      "vectors_count": 0,
      "indexed_vectors_count": 0,
      "points_count": 0,
      "status": "green",
      "optimizer_status": "ok"
    }
  }
}
```

**Error Response:**
```json
{
  "detail": "Failed to reset vector database: [error message]"
}
```

**Status Codes:**
- `200` - Reset successful
- `500` - Reset failed

### Health and Monitoring

#### Overall Health Check
Check system health status.

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "database": "healthy",
    "rag_system": "healthy", 
    "ai_agent": "healthy"
  }
}
```

#### AI Agent Health
Check AI agent specific health.

```http
GET /api/agent/health
```

#### Prometheus Metrics
Get system metrics for monitoring.

```http
GET /metrics
```

## 📊 Response Format

All API responses follow a consistent format:

### Success Response
```json
{
  "status": "success",
  "message": "Operation completed successfully",
  "data": { ... },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Error Response
```json
{
  "status": "error", 
  "message": "Error description",
  "error_code": "VALIDATION_ERROR",
  "details": { ... },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## 🔍 Error Codes

| Code | Description | HTTP Status |
|------|-------------|-------------|
| `VALIDATION_ERROR` | Invalid request data | 400 |
| `AUTHENTICATION_ERROR` | Invalid credentials | 401 |
| `PERMISSION_DENIED` | Insufficient permissions | 403 |
| `NOT_FOUND` | Resource not found | 404 |
| `RATE_LIMIT_EXCEEDED` | Too many requests | 429 |
| `INTERNAL_ERROR` | Server error | 500 |
| `SERVICE_UNAVAILABLE` | Service temporarily down | 503 |

## 📝 Examples

### Complete Chat Workflow

```bash
# 1. Create session
SESSION_RESPONSE=$(curl -s -X POST "http://localhost:8000/api/agent/sessions" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"user_id": "engineer1"}')

SESSION_ID=$(echo $SESSION_RESPONSE | jq -r '.data.session_id')

# 2. Chat with AI
curl -X POST "http://localhost:8000/api/agent/chat" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d "{
    \"session_id\": \"$SESSION_ID\",
    \"message\": \"Calculate settlement for 800 kN load with Young modulus 40 MPa\",
    \"include_rag\": true
  }"

# 3. Get conversation history  
curl -X GET "http://localhost:8000/api/agent/sessions/$SESSION_ID/history" \
  -H "X-API-Key: $API_KEY"
```

### Batch Calculations

```bash
# Multiple settlement calculations
for load in 500 800 1200; do
  curl -X POST "http://localhost:8000/api/calculations/settlement" \
    -H "Content-Type: application/json" \
    -H "X-API-Key: $API_KEY" \
    -d "{
      \"load\": $load,
      \"young_modulus\": 50000,
      \"description\": \"Load case $load kN\"
    }"
done
```

## 🛡️ Rate Limiting

Default rate limits:
- **Authenticated users**: 100 requests/minute
- **Admin users**: 500 requests/minute
- **Unauthenticated**: 10 requests/minute

Rate limit headers:
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1705392600
```

## 🔧 Configuration

### Environment Variables

Key configuration options:

```bash
# API Settings
HOST=0.0.0.0
PORT=8000
DEBUG=false

# Rate Limiting
ROCSCIENCE_RATE_LIMIT_PER_MINUTE=100

# AI/ML Services
GOOGLE_API_KEY=your-api-key
QDRANT_URL=http://localhost:6333

# Security
ROCSCIENCE_SECRET_KEY=your-secret-key
```

## 📚 SDKs and Client Libraries

### Python SDK Example

```python
import requests

class RocscienceClient:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.headers = {"X-API-Key": api_key}
    
    def create_session(self, user_id):
        response = requests.post(
            f"{self.base_url}/api/agent/sessions",
            json={"user_id": user_id},
            headers=self.headers
        )
        return response.json()["data"]["session_id"]
    
    def chat(self, session_id, message, include_rag=True):
        response = requests.post(
            f"{self.base_url}/api/agent/chat",
            json={
                "session_id": session_id,
                "message": message, 
                "include_rag": include_rag
            },
            headers=self.headers
        )
        return response.json()["data"]

# Usage
client = RocscienceClient("http://localhost:8000", "your-api-key")
session_id = client.create_session("engineer1")
result = client.chat(session_id, "Calculate settlement for 500 kN load")
```

### JavaScript SDK Example

```javascript
class RocscienceAPI {
  constructor(baseUrl, apiKey) {
    this.baseUrl = baseUrl;
    this.headers = { 'X-API-Key': apiKey };
  }

  async createSession(userId) {
    const response = await fetch(`${this.baseUrl}/api/agent/sessions`, {
      method: 'POST',
      headers: { ...this.headers, 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId })
    });
    const data = await response.json();
    return data.data.session_id;
  }

  async chat(sessionId, message, includeRag = true) {
    const response = await fetch(`${this.baseUrl}/api/agent/chat`, {
      method: 'POST', 
      headers: { ...this.headers, 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        session_id: sessionId,
        message: message,
        include_rag: includeRag 
      })
    });
    return await response.json();
  }
}

// Usage
const api = new RocscienceAPI('http://localhost:8000', 'your-api-key');
const sessionId = await api.createSession('engineer1');
const result = await api.chat(sessionId, 'Calculate bearing capacity');
```

## 🧪 Testing

Use the interactive API documentation at `http://localhost:8000/docs` to test endpoints with a web interface.

---

*For more examples and advanced usage, see the [User Guide](./USER_GUIDE.md) and [Development Guide](./DEVELOPMENT.md).*
