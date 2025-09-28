# Rocscience AI Assistant Frontend

A modern React/Next.js frontend for the Rocscience Geotechnical AI Assistant, built with Assistant UI components.

## Features

- **Modern Chat Interface**: Clean, responsive chat UI similar to ChatGPT
- **Source Display**: Shows the sources and references used by the AI in its responses
- **Tool Call Visualization**: Displays calculation results and tool usage
- **Real-time Communication**: Connects to your FastAPI backend
- **Responsive Design**: Works on desktop and mobile devices

## Setup

### Prerequisites

- Node.js 18+ 
- Your FastAPI backend running on http://localhost:8000

### Installation

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create environment file (already exists):
```bash
# .env.local already contains:
FASTAPI_BASE_URL=http://localhost:8000
NEXT_PUBLIC_FASTAPI_BASE_URL=http://localhost:8000
```

4. Start the development server:
```bash
npx next dev
```

The frontend will be available at http://localhost:3000

## Key Components

### Chat Component (`/components/Chat.tsx`)
- Main chat interface with streaming responses
- Shows typing indicators and loading states
- Handles message history and timestamps

### MessageSourceDisplay Component (`/components/MessageSourceDisplay.tsx`)
- **Expandable source viewer** - Click the sources button to see:
  - Document sources with relevance scores
  - Tool calls and calculation results
  - Links to original web sources
- Color-coded by source type (documents vs tools)

### Header Component (`/components/Header.tsx`)
- Application branding and status
- Settings panel (expandable)

## API Integration

The frontend connects to your FastAPI backend through `/api/chat/route.ts`:
- Converts chat messages to FastAPI format
- Handles streaming responses
- Processes source metadata for the source display feature

## Usage

1. **Ask Questions**: Type in the chat input (supports multi-line with Shift+Enter)
2. **View Sources**: Click "Sources (N)" below AI responses to see:
   - 📄 Document sources with relevance scores
   - 🟢 Tool calls and calculations
   - 🔗 Links to original web content
3. **Session Context**: Messages maintain context throughout the conversation

## Architecture

```
Frontend (Next.js) → API Route → FastAPI Backend
     ↓                 ↓              ↓
   Chat UI         Format/Stream    AI Agent
     ↓                 ↓              ↓  
Source Display ← Response Parser ← RAG + Tools
```

## Development

Start both servers:
1. **FastAPI Backend**: `uvicorn app:app --reload` (port 8000)
2. **Frontend**: `npx next dev` (port 3000)

### File Structure
```
src/
├── app/
│   ├── api/chat/route.ts    # FastAPI integration
│   └── page.tsx             # Main page
├── components/
│   ├── Chat.tsx             # Main chat component  
│   ├── Header.tsx           # App header
│   └── MessageSourceDisplay.tsx # Source viewer
└── .env.local               # Environment config
```

## Troubleshooting

**Backend Connection**: Ensure FastAPI is running on port 8000
**CORS Issues**: Your FastAPI should allow origin http://localhost:3000
**Streaming**: Check browser dev tools network tab for API response issues

## Production

1. Build: `npm run build`  
2. Start: `npm start`
3. Update `.env.local` with production API URL
