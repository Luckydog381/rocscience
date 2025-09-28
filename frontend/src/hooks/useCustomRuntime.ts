import { useExternalStoreRuntime } from "@assistant-ui/react";
import { useState, useCallback, useMemo } from "react";

interface CustomRuntimeConfig {
  api: string;
}

interface MessageMetadata {
  sources?: Array<Record<string, unknown>>;
  session_id?: string;
  tool_calls?: Array<Record<string, unknown>>;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: Array<{ type: "text"; text: string }>;
  createdAt: Date;
  metadata?: MessageMetadata;
}

export function useCustomRuntimeProvider(config: CustomRuntimeConfig) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isRunning, setIsRunning] = useState(false);

  const append = useCallback(async (message: { role: "user"; content: Array<{ type: "text"; text: string }> }) => {
    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: message.content,
      createdAt: new Date(),
    };

    setMessages(prev => [...prev, userMessage]);
    setIsRunning(true);

    try {
      const response = await fetch(config.api, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          messages: [...messages, userMessage].map(m => ({
            role: m.role,
            content: m.content[0]?.text || "",
          })),
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      
      const assistantMessage: Message = {
        id: Date.now().toString() + "_assistant",
        role: "assistant",
        content: [{ type: "text", text: data.data?.response || data.content || "No response" }],
        createdAt: new Date(),
        metadata: {
          sources: data.data?.sources || [],
          session_id: data.data?.session_id,
          tool_calls: data.data?.tool_results || [],
        },
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error("Error sending message:", error);
      const errorMessage: Message = {
        id: Date.now().toString() + "_error",
        role: "assistant",
        content: [{ 
          type: "text", 
          text: "Sorry, I encountered an error while processing your request. Please try again." 
        }],
        createdAt: new Date(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsRunning(false);
    }
  }, [config.api, messages]);

  const runtime = useMemo(() => ({
    messages,
    isRunning,
    append,
    reload: () => Promise.resolve(),
    cancel: () => setIsRunning(false),
    onNew: () => Promise.resolve(),
    convertMessage: (message: Message) => message,
  }), [messages, isRunning, append]);

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return useExternalStoreRuntime(runtime as any);
}