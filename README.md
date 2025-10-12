# Rocsience AI Agent

An intelligent AI-powered document assistant that combines **RAG (Retrieval-Augmented Generation)** with **Google Gemini AI** to answer questions about your documents.

---

## 📋 What's Included

- **Backend**: FastAPI with LangChain agent, RAG service, and calculation tools
- **Frontend**: Next.js chat interface with session management
- **Database**: SQLite for session/message storage
- **Vector Store**: Qdrant Cloud for document embeddings
- **LLM**: Google Gemini 2.5 Flash

---

## 🚀 Quick Start

### Step 1: Get API Keys

1. **Google Gemini API Key**: Get from [Google AI Studio](https://makersuite.google.com/app/apikey)
2. **Qdrant Cloud**: Sign up at [Qdrant Cloud](https://cloud.qdrant.io/) and create a cluster

### Step 2: Configure Environment

Create a `.env` file in the project root:

```properties
GOOGLE_API_KEY="your_google_api_key_here"
QDRANT_URL="https://your-instance.aws.cloud.qdrant.io:6333"
QDRANT_API_KEY="your_qdrant_api_key_here"
QDRANT_COLLECTION_NAME="documents"
EMBEDDING_MODEL="models/embedding-001"
LLM_MODEL="gemini-2.5-flash"
VECTOR_SIZE=768
SPARSE_MODEL_NAME="Qdrant/bm25"
RAG_TOP_K=3
```

### Step 3: Run with Docker

```bash
docker-compose -f docker-compose.simple.yml up --build
```

### Step 4: Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## 🛠️ Docker Commands

```bash
# Start
docker-compose -f docker-compose.simple.yml up

# Start in background
docker-compose -f docker-compose.simple.yml up -d

# Stop
docker-compose -f docker-compose.simple.yml down

# Rebuild after changes
docker-compose -f docker-compose.simple.yml up --build

# View logs
docker-compose -f docker-compose.simple.yml logs -f
```

After running the project for the first time, it will takes a while for the documents to be ingested. You can check the logs to see the progress.

---

Built with FastAPI, Next.js, Google Gemini, and Qdrant
