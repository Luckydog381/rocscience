"use client";

"use client";

import { useState, useEffect, useMemo, memo } from "react";
import { AssistantRuntimeProvider, useLocalRuntime, type ChatModelAdapter } from "@assistant-ui/react";
import { Thread } from "@/components/ui/assistant-ui/thread-with-animation";
import { Brain, Menu } from "lucide-react";
import axios from "axios";
import { sessionStorage, type ChatSession, type ChatMessage } from "@/lib/session-storage";
import { SessionSidebar } from "@/components/ui/session-sidebar";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

interface ChatInterfaceProps {
  activeSession: ChatSession | null;
  onMessageSent: (message: Omit<ChatMessage, "id">) => void;
}

const ChatInterface = memo(function ChatInterface({ activeSession, onMessageSent }: ChatInterfaceProps) {
  // Convert session messages to initial messages format
  const initialMessages = useMemo(() => {
    if (activeSession && activeSession.messages.length > 0) {
      return activeSession.messages.map((msg) => ({
        role: msg.role,
        content: [{ type: "text" as const, text: msg.content }],
        // Include RAG results in metadata for assistant messages
        metadata: msg.role === "assistant" && msg.ragResults ? {
          custom: {
            ragResults: msg.ragResults
          }
        } : undefined
      }));
    }
    return [];
  }, [activeSession?.id, activeSession?.messages.length]);
  
  const ragAdapter: ChatModelAdapter = {
    async *run({ messages, abortSignal: _abortSignal }) {
      const lastMessage = messages[messages.length - 1];
      if (lastMessage.role !== "user") return;

      const userQuery = lastMessage.content
        .filter((c) => c.type === "text")
        .map((c) => (c as any).text)
        .join("\n");

      // Save user message to session
      if (activeSession) {
        onMessageSent({
          role: "user",
          content: userQuery,
          timestamp: Date.now(),
        });
      }

      try {
        // Use new session-based chat endpoint
        if (!activeSession) {
          throw new Error("No active session");
        }

        const response = await axios.post(
          `${API_BASE}/sessions/${activeSession.id}/chat`,
          { message: userQuery }
        );

        const answer = response.data.response || "I couldn't process your request.";
        const toolUsed = response.data.tool_used || "none";
        const ragResults = response.data.rag_results || null;
        const toolsExecuted = response.data.tools_executed || null;
        
        // Just use the answer without appending tool details to text
        let finalAnswer = answer;

        // Save assistant message to session with RAG results
        if (activeSession) {
          onMessageSent({
            role: "assistant",
            content: finalAnswer,
            timestamp: Date.now(),
            ragResults: ragResults  // Save RAG results with the message
          });
        }

        // Yield with metadata including RAG results
        yield {
          content: [{ type: "text" as const, text: finalAnswer }],
          metadata: {
            custom: {
              toolUsed: toolUsed,
              toolsExecuted: toolsExecuted,
              ragResults: ragResults  // Pass RAG results to display component
            }
          }
        };
      } catch (error: any) {
        console.error("Query error:", error);
        const errorMessage = error.response?.data?.detail 
          || "Sorry, I encountered an error. Please make sure the backend is running.";
        
        // Save error message to session
        if (activeSession) {
          onMessageSent({
            role: "assistant",
            content: errorMessage,
            timestamp: Date.now(),
          });
        }

        yield {
          content: [
            {
              type: "text" as const,
              text: errorMessage,
            },
          ],
        };
      }
    },
  };

  const runtime = useLocalRuntime(ragAdapter, {
    initialMessages: initialMessages,
  });

  // Don't use key prop - let React handle updates naturally
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <div className="flex h-full flex-col">
        <Thread />
      </div>
    </AssistantRuntimeProvider>
  );
});

export default function Home() {
  const [showSidebar, setShowSidebar] = useState(false);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSession, setActiveSession] = useState<ChatSession | null>(null);

  // Load sessions on mount
  useEffect(() => {
    const initializeSessions = async () => {
      // Load local sessions first
      const localSessions = sessionStorage.getSessions();
      
      if (localSessions.length === 0) {
        // No local sessions, create one via API
        await handleNewSession();
      } else {
        setSessions(localSessions);
        const active = sessionStorage.getActiveSession();
        setActiveSession(active);
      }
    };
    
    initializeSessions();
  }, []);

  const handleNewSession = async () => {
    try {
      // Create session on backend
      const response = await axios.post(`${API_BASE}/sessions`);
      const backendSession = response.data;
      
      // Create local session with backend ID
      const newSession: ChatSession = {
        id: backendSession.id,
        title: `New Chat ${new Date().toLocaleString()}`,
        messages: [],
        createdAt: new Date(backendSession.created_at).getTime(),
        updatedAt: new Date(backendSession.created_at).getTime(),
      };
      
      sessionStorage.saveSession(newSession);
      setSessions(sessionStorage.getSessions());
      setActiveSession(newSession);
    } catch (error) {
      console.error("Failed to create session on backend:", error);
      // Fallback to local-only session
      const newSession = sessionStorage.createSession();
      setSessions(sessionStorage.getSessions());
      setActiveSession(newSession);
    }
  };

  const handleSelectSession = (id: string) => {
    const session = sessionStorage.getSession(id);
    if (session) {
      sessionStorage.setActiveSession(id);
      setActiveSession(session);
    }
  };

  const handleDeleteSession = async (id: string) => {
    try {
      // Delete from backend
      await axios.delete(`${API_BASE}/sessions/${id}`);
    } catch (error) {
      console.error("Failed to delete session from backend:", error);
    }
    
    // Delete from localStorage regardless
    sessionStorage.deleteSession(id);
    const updatedSessions = sessionStorage.getSessions();
    setSessions(updatedSessions);

    // If deleted active session, create new one
    if (activeSession?.id === id) {
      if (updatedSessions.length > 0) {
        const newActive = updatedSessions[0];
        sessionStorage.setActiveSession(newActive.id);
        setActiveSession(newActive);
      } else {
        await handleNewSession(); // Create new session via API
      }
    }
  };

  const handleMessageSent = (message: Omit<ChatMessage, "id">) => {
    if (activeSession) {
      sessionStorage.addMessage(activeSession.id, message);
      // Refresh active session to get updated messages
      const updated = sessionStorage.getSession(activeSession.id);
      if (updated) {
        setActiveSession(updated);
        setSessions(sessionStorage.getSessions());
      }
    }
  };

  return (
    <div className="relative h-screen overflow-hidden bg-gradient-to-br from-gray-950 via-gray-900 to-black">
      {/* Animated Background */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute -top-1/2 -left-1/2 w-full h-full bg-gradient-to-br from-gray-500/10 to-transparent rounded-full blur-3xl animate-pulse"></div>
        <div className="absolute -bottom-1/2 -right-1/2 w-full h-full bg-gradient-to-tl from-gray-600/10 to-transparent rounded-full blur-3xl animate-pulse"></div>
      </div>

      <div className="relative z-10 flex h-full">
        {/* Session Sidebar */}
        {showSidebar && (
          <div className="w-80 flex-shrink-0">
            <SessionSidebar
              sessions={sessions}
              activeSessionId={activeSession?.id || null}
              onSelectSession={handleSelectSession}
              onNewSession={handleNewSession}
              onDeleteSession={handleDeleteSession}
              onClose={() => setShowSidebar(false)}
            />
          </div>
        )}

        {/* Main Content */}
        <div className="flex-1 flex flex-col">
          {/* Header */}
          <header className="backdrop-blur-xl bg-white/5 border-b border-white/10 px-6 py-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <button
                  onClick={() => setShowSidebar(!showSidebar)}
                  className="rounded-lg p-2 text-white/60 hover:bg-white/10 hover:text-white transition-all"
                  aria-label="Toggle sidebar"
                  title="Toggle chat history"
                >
                  <Menu className="h-5 w-5" />
                </button>
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-gray-600 to-gray-800 shadow-lg shadow-gray-500/50">
                  <Brain className="h-6 w-6 text-white" />
                </div>
                <div>
                  <h1 className="text-xl font-bold bg-gradient-to-r from-gray-200 to-gray-400 bg-clip-text text-transparent">
                    Neural RAG Engine
                  </h1>
                  <p className="text-xs text-gray-400">
                    {activeSession?.title || "AI-Powered Document Intelligence"}
                  </p>
                </div>
              </div>
            </div>
          </header>

          {/* Chat Area */}
          <main className="flex-1 overflow-hidden">
            <div className="mx-auto h-full max-w-4xl">
              <ChatInterface
                key={activeSession?.id || 'default'}
                activeSession={activeSession}
                onMessageSent={handleMessageSent}
              />
            </div>
          </main>
        </div>
      </div>

      <style jsx>{`
        :global(.aui-root) {
          height: 100%;
        }
      `}</style>
    </div>
  );
}
