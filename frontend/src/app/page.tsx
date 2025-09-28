"use client";

import { useState } from "react";
import { Chat } from "@/components/Chat";
import { Header } from "@/components/Header";
import { SessionManager } from "@/components/SessionManager";

export default function Home() {
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);

  const handleSessionCreated = (sessionId: string) => {
    setCurrentSessionId(sessionId);
  };

  const handleSessionChange = (sessionId: string) => {
    setCurrentSessionId(sessionId);
  };

  const handleNewSession = () => {
    // Create a completely new session (clear current)
    setCurrentSessionId(null);
  };

  return (
    <div className="flex h-screen flex-col bg-background">
      <div className="border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="flex h-14 items-center justify-between px-4">
          <Header />
          <SessionManager 
            currentSessionId={currentSessionId}
            onSessionChange={handleSessionChange}
            onNewSession={handleNewSession}
          />
        </div>
      </div>
      <div className="flex-1 overflow-hidden">
        <div className="h-full max-w-4xl mx-auto p-4">
          <Chat 
            sessionId={currentSessionId}
            onSessionCreated={handleSessionCreated}
          />
        </div>
      </div>
    </div>
  );
}