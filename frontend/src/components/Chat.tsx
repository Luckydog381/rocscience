"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Bot, User } from "lucide-react";
import { MessageSourceDisplay } from "./MessageSourceDisplay";

interface MessageMetadata {
  sources?: Array<{
    source: string;
    content: string;
    score?: number;
    metadata?: Record<string, unknown>;
  }>;
  session_id?: string;
  tool_calls?: Array<Record<string, unknown>>;
  tool_calls_detailed?: Array<Record<string, unknown>>;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  metadata?: MessageMetadata;
}

interface ChatProps {
  sessionId: string | null;
  onSessionCreated?: (sessionId: string) => void;
}

export function Chat({ sessionId, onSessionCreated }: ChatProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Load messages when session changes
  useEffect(() => {
    const loadSessionMessages = async () => {
      if (sessionId) {
        console.log('Loading messages for session:', sessionId);
        try {
          // Load chat history for the selected session
          const response = await fetch(`/api/sessions/${sessionId}/messages`);
          console.log('Session messages response:', response.status);
          if (response.ok) {
            const data = await response.json();
            console.log('Session messages data:', data);
            // Convert the messages to our format
            const loadedMessages: Message[] = data.messages?.map((msg: unknown, index: number) => {
              const messageData = msg as Record<string, unknown>;
              return {
                id: `${sessionId}-${index}`,
                role: messageData.role as "user" | "assistant",
                content: String(messageData.content || ''),
                timestamp: new Date((messageData.timestamp as string) || Date.now()),
                metadata: messageData.metadata as MessageMetadata || {}
              };
            }) || [];
            console.log('Loaded messages:', loadedMessages);
            setMessages(loadedMessages);
          } else {
            console.log('Failed to load messages, starting fresh');
            // If we can't load messages, start fresh
            setMessages([]);
          }
        } catch (error) {
          console.error('Error loading session messages:', error);
          setMessages([]);
        }
      } else {
        // No session selected, clear messages
        setMessages([]);
      }
    };

    loadSessionMessages();
  }, [sessionId]);

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input.trim(),
      timestamp: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: userMessage.content,
          session_id: sessionId,
          include_rag: true,
          max_tool_calls: 3,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      // Handle JSON response
      const data = await response.json();
      
      // Update session ID if received
      if (data.session_id && !sessionId && onSessionCreated) {
        onSessionCreated(data.session_id);
      }

      const assistantMessage: Message = {
        id: Date.now().toString() + "_assistant",
        role: "assistant",
        content: data.response || "No response received",
        timestamp: new Date(),
        metadata: {
          sources: data.sources || [],
          session_id: data.session_id,
          tool_calls: data.tool_calls || [],
          tool_calls_detailed: data.tool_calls_detailed || [],
        },
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error("Error sending message:", error);
      const errorMessage: Message = {
        id: Date.now().toString() + "_error",
        role: "assistant",
        content: "Sorry, I encountered an error while processing your request. Please try again.",
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const adjustTextareaHeight = () => {
    const textarea = textareaRef.current;
    if (textarea) {
      textarea.style.height = "auto";
      textarea.style.height = Math.min(textarea.scrollHeight, 120) + "px";
    }
  };

  useEffect(() => {
    adjustTextareaHeight();
  }, [input]);

  return (
    <div className="flex flex-col h-full bg-white rounded-lg border border-gray-200 shadow-sm">
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && !sessionId && (
          <div className="text-center text-gray-500 mt-8">
            <Bot className="h-12 w-12 mx-auto mb-4 text-gray-400" />
            <h2 className="text-xl font-semibold mb-2">Welcome to Rocscience AI Assistant</h2>
            <p className="mb-3">Ask me anything about geotechnical engineering, soil mechanics, or use the calculation tools.</p>
            <p className="text-sm text-blue-600 bg-blue-50 inline-block px-3 py-1 rounded-full">
              💡 A new session will be created automatically with your first message
            </p>
          </div>
        )}

        {messages.length === 0 && sessionId && (
          <div className="text-center text-gray-500 mt-8">
            <Bot className="h-12 w-12 mx-auto mb-4 text-gray-400" />
            <h2 className="text-xl font-semibold mb-2">Session Ready</h2>
            <p className="mb-3">Continue your conversation or start fresh in this session.</p>
            <p className="text-sm text-green-600 bg-green-50 inline-block px-3 py-1 rounded-full">
              📝 Session: {sessionId.slice(0, 8)}...
            </p>
          </div>
        )}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`flex items-start space-x-2 max-w-3xl ${
                message.role === "user" ? "flex-row-reverse space-x-reverse" : ""
              }`}
            >
              <div
                className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
                  message.role === "user"
                    ? "bg-blue-600 text-white"
                    : "bg-gray-100 text-gray-600"
                }`}
              >
                {message.role === "user" ? (
                  <User className="h-4 w-4" />
                ) : (
                  <Bot className="h-4 w-4" />
                )}
              </div>
              
              <div className="flex-1 min-w-0">
                <div
                  className={`rounded-lg px-4 py-2 ${
                    message.role === "user"
                      ? "bg-blue-600 text-white"
                      : "bg-gray-100 text-gray-900"
                  }`}
                >
                  <div className="whitespace-pre-wrap break-words">
                    {message.content}
                  </div>
                </div>
                
                {/* Show sources for assistant messages */}
                {message.role === "assistant" && message.metadata && (
                  <MessageSourceDisplay
                    sources={message.metadata.sources}
                    sessionId={message.metadata.session_id}
                    toolCalls={message.metadata.tool_calls as never}
                    toolCallsDetailed={message.metadata.tool_calls_detailed as never}
                  />
                )}
                
                <div className="text-xs text-gray-500 mt-1">
                  {message.timestamp.toLocaleTimeString()}
                </div>
              </div>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex justify-start">
            <div className="flex items-start space-x-2 max-w-3xl">
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gray-100 text-gray-600 flex items-center justify-center">
                <Bot className="h-4 w-4" />
              </div>
              <div className="bg-gray-100 rounded-lg px-4 py-2">
                <div className="flex space-x-1">
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} />
                  <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
                </div>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="border-t border-gray-200 p-4">
        <div className="flex items-end space-x-2">
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask me about geotechnical engineering..."
              className="w-full resize-none border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              rows={1}
              disabled={isLoading}
            />
          </div>
          <button
            onClick={sendMessage}
            disabled={!input.trim() || isLoading}
            className="bg-blue-600 text-white p-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}