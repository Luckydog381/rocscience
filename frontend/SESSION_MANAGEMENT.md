# Chat Session Management

## Features Added

### 🎯 **Session Management**
- **Create New Sessions**: Click "New Chat" button to start fresh conversations
- **Session History**: Click hamburger menu (☰) to view all past chat sessions
- **Auto-Save**: All messages are automatically saved to localStorage
- **Switch Sessions**: Click any session in the sidebar to load it
- **Delete Sessions**: Hover over a session and click trash icon to delete

### 📁 **Session Storage**
Location: `localStorage` in browser
- Sessions persist across browser refreshes
- Each session stores:
  - Unique ID
  - Title (auto-generated from first message)
  - All messages (user + AI)
  - Creation and update timestamps
  - Message count

### 🎨 **UI Components**

#### **SessionSidebar** (`components/ui/session-sidebar.tsx`)
- Collapsible sidebar with session list
- Shows session title, date, and message count
- Delete button (appears on hover)
- Active session highlighted with cyan border

#### **Session Storage Utilities** (`lib/session-storage.ts`)
- `getSessions()`: Get all sessions
- `createSession()`: Create new session
- `addMessage()`: Add message to session
- `deleteSession()`: Remove session
- `getActiveSession()`: Get current session
- Auto-generates titles from first user message

### 🔄 **How It Works**

1. **On First Load**:
   - Creates a "Welcome Chat" session if no sessions exist
   - Loads last active session

2. **When You Send a Message**:
   - User message saved to active session
   - AI response saved when received
   - Session title auto-generated from first message

3. **Switching Sessions**:
   - Click session in sidebar
   - Becomes new active session
   - Previous session preserved

4. **Creating New Session**:
   - Click "New Chat" button (header or sidebar)
   - Fresh conversation starts
   - Previous session saved automatically

### 💾 **Data Persistence**

All data is stored in browser localStorage:
```javascript
// Storage keys
"rag_chat_sessions" // Array of all sessions
"rag_active_session" // ID of current session
```

**Note**: Data is per-browser. Clearing browser data will delete sessions.

### 🚀 **Usage**

1. **Start Chatting**: Type in the composer at the bottom
2. **View History**: Click ☰ menu icon in header
3. **New Chat**: Click "New Chat" button
4. **Switch Sessions**: Click any session in sidebar
5. **Delete Session**: Hover over session → click trash icon

### 🎯 **Future Enhancements**

Potential improvements:
- Export/import sessions
- Search within sessions
- Backend sync for multi-device support
- Session tags/categories
- Star/favorite sessions
- Session sharing
