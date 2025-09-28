# User Guide - Rocscience Geotechnical AI Agent

## 🎯 Overview

The Rocscience Geotechnical AI Agent is an intelligent assistant designed to help geotechnical engineers with:
- Settlement calculations
- Bearing capacity analysis  
- Document search across Rocscience documentation
- AI-powered conversation about geotechnical concepts

## 🚀 Getting Started

### Accessing the System

The AI Agent is available through:
- **Web Interface**: `http://localhost:8000/docs` (Interactive API documentation)
- **REST API**: Direct HTTP requests to endpoints
- **Command Line**: Using curl or similar tools

### Authentication

#### Option 1: API Key (Recommended)
1. Contact your administrator to get an API key
2. Include the API key in your requests:
   ```bash
   curl -H "X-API-Key: your-api-key" http://localhost:8000/api/agent/chat
   ```

#### Option 2: JWT Token
1. Obtain a JWT token from the authentication endpoint
2. Include in Authorization header:
   ```bash
   curl -H "Authorization: Bearer your-jwt-token" http://localhost:8000/api/agent/chat
   ```

## 💬 Chat Interface

### Starting a Conversation

1. **Create a Session**:
   ```bash
   curl -X POST "http://localhost:8000/api/agent/sessions" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: your-api-key" \
     -d '{"user_id": "your-username"}'
   ```

2. **Chat with the AI**:
   ```bash
   curl -X POST "http://localhost:8000/api/agent/chat" \
     -H "Content-Type: application/json" \
     -H "X-API-Key: your-api-key" \
     -d '{
       "session_id": "session-id-from-step-1",
       "message": "Calculate settlement for a 500 kN load with Young modulus of 30 MPa",
       "include_rag": true
     }'
   ```

### Conversation Features

- **Session Persistence**: Your conversation history is saved across sessions
- **Context Awareness**: The AI remembers previous calculations and context
- **Tool Integration**: Automatic detection and execution of calculation tools
- **Document Search**: RAG-powered search across Rocscience documentation

## 🔧 Geotechnical Calculations

### Settlement Analysis

**What it does**: Calculates immediate settlement using elastic theory

**How to use**:
```bash
"Calculate settlement for 1000 kN load with 50 MPa Young's modulus"
```

**Parameters**:
- `load`: Applied load (kN)
- `young_modulus`: Young's modulus (kPa or MPa)

**Output**: Settlement in millimeters with calculation details

### Bearing Capacity Analysis

**What it does**: Calculates ultimate bearing capacity using Terzaghi method

**How to use**:
```bash
"Calculate bearing capacity for 2m diameter footing, 1.5m depth, friction angle 30°, unit weight 18 kN/m³"
```

**Parameters**:
- `footing_diameter`: Footing diameter (m)
- `footing_depth`: Depth of footing (m)  
- `friction_angle`: Soil friction angle (degrees)
- `unit_weight`: Soil unit weight (kN/m³)

**Output**: Ultimate bearing capacity with safety factors

## 📚 Document Search (RAG)

### How It Works

The AI can search through Rocscience documentation to answer questions about:
- Software features and capabilities
- Analysis methods and theories
- Best practices and guidelines
- Technical specifications

### Example Queries

```bash
# Software-specific questions
"How does CPT analysis work in Settle3?"
"What are the modeling requirements for Slide2?"

# Technical concepts
"Explain the difference between drained and undrained analysis"
"What is the Mohr-Coulomb failure criterion?"

# Best practices
"What mesh size should I use for finite element analysis?"
"How to interpret settlement analysis results?"
```

## 🎮 Example Workflows

### Workflow 1: Foundation Design

1. **Start Session**: Create a new chat session
2. **Ask About Requirements**: "What factors should I consider for foundation design?"
3. **Calculate Settlement**: "Calculate settlement for 800 kN load, Young's modulus 25 MPa"
4. **Check Bearing Capacity**: "Calculate bearing capacity for 1.8m footing, depth 1.2m, φ=28°, γ=19 kN/m³"
5. **Get Recommendations**: "Is this settlement acceptable for a residential building?"

### Workflow 2: Research and Analysis

1. **Literature Search**: "Find information about CPT correlations for clay soils"
2. **Compare Methods**: "What's the difference between Hansen and Vesic bearing capacity methods?"
3. **Validate Results**: "Verify my settlement calculation with alternative methods"

### Workflow 3: Software Help

1. **Feature Questions**: "How to set up staged construction in RS3?"
2. **Troubleshooting**: "Why am I getting convergence issues in my analysis?"
3. **Best Practices**: "What element types work best for embankment analysis?"

## 📊 Understanding Results

### Settlement Calculation Results

```json
{
  "status": "success",
  "data": {
    "settlement_mm": 12.5,
    "calculation_details": {
      "load_kn": 1000,
      "youngs_modulus_kpa": 50000,
      "formula_used": "settlement = load / youngs_modulus"
    },
    "interpretation": "This settlement is within typical acceptable limits for most structures"
  }
}
```

### Bearing Capacity Results

```json
{
  "status": "success", 
  "data": {
    "ultimate_bearing_capacity_kpa": 1247.3,
    "bearing_capacity_factors": {
      "nq": 18.4,
      "nr": 15.7
    },
    "safety_factor": 3.0,
    "allowable_bearing_capacity_kpa": 415.8
  }
}
```

### Chat Response Format

```json
{
  "status": "success",
  "data": {
    "response": "Based on your parameters, the calculated settlement is 12.5 mm...",
    "session_id": "session-123",
    "tool_calls": [
      {
        "tool": "settlement_calculator",
        "parameters": {"load": 1000, "young_modulus": 50000},
        "result": {"settlement_mm": 12.5}
      }
    ],
    "rag_context": ["Document 1: Settlement analysis methods...", "Document 2: Acceptable settlement limits..."]
  }
}
```

## 🛠️ Advanced Features

### Session Management

- **View History**: `GET /api/agent/sessions/{session_id}/history`
- **List Sessions**: `GET /api/agent/sessions?user_id=your-username`
- **Delete Session**: `DELETE /api/agent/sessions/{session_id}`

### Tool Discovery

- **List Available Tools**: `GET /api/agent/tools`
- **Get Tool Details**: Check what calculation tools are available

### Health Monitoring

- **System Status**: `GET /health`
- **AI Agent Status**: `GET /api/agent/health`

## 🚨 Troubleshooting

### Common Issues

**"Tool not found" errors**:
- Check that your query includes specific numerical parameters
- Use natural language: "Calculate X for Y with Z parameters"

**Authentication errors**:
- Verify your API key is correct and not expired
- Ensure you're including the `X-API-Key` header

**Session errors**:
- Check that your session_id is valid and not expired
- Create a new session if needed

**Slow responses**:
- Large document searches may take 5-10 seconds
- Complex calculations are typically fast (<1 second)

### Getting Help

1. **Check System Status**: Visit `/health` endpoints
2. **Review Error Messages**: API returns detailed error information
3. **Contact Support**: Reach out to your system administrator

## 📈 Tips for Best Results

### Writing Effective Prompts

**Good Examples**:
- "Calculate settlement for 500 kN load with Young's modulus 30,000 kPa"
- "Find information about CPT analysis methods in Settle3"
- "Compare Hansen and Vesic bearing capacity theories"

**Avoid**:
- Vague requests: "Help me with calculations"
- Missing parameters: "Calculate settlement"
- Overly complex multi-part questions

### Leveraging Context

- **Build on Previous Conversations**: Reference earlier calculations
- **Ask Follow-up Questions**: "What if I increase the load to 800 kN?"
- **Request Interpretations**: "Is this settlement value acceptable?"

### Using RAG Effectively

- **Be Specific**: Ask about particular software features or methods
- **Use Keywords**: Include relevant technical terms
- **Ask for Sources**: Request references to specific documentation

## 🔐 Privacy and Security

- **Session Data**: Conversations are stored temporarily and can be deleted
- **Calculations**: No sensitive project data is permanently stored
- **Access Control**: Use API keys to control system access
- **Audit Logs**: All interactions are logged for security purposes

## 📞 Support and Feedback

- **Technical Issues**: Contact your system administrator
- **Feature Requests**: Submit through your organization's process
- **Bug Reports**: Include session IDs and error messages
- **Training**: Request additional user training if needed

---

*This guide covers the core functionality of the Rocscience Geotechnical AI Agent. For technical details, see the [API Reference](./API_REFERENCE.md) or [Development Guide](./DEVELOPMENT.md).*
