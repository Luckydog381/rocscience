"use client";

import { MessageSquare, Plus, Trash2, X } from "lucide-react";
import { ChatSession } from "@/lib/session-storage";

interface SessionSidebarProps {
  sessions: ChatSession[];
  activeSessionId: string | null;
  onSelectSession: (id: string) => void;
  onNewSession: () => void;
  onDeleteSession: (id: string) => void;
  onClose: () => void;
}

export function SessionSidebar({
  sessions,
  activeSessionId,
  onSelectSession,
  onNewSession,
  onDeleteSession,
  onClose,
}: SessionSidebarProps) {
  return (
    <div className="flex h-full flex-col backdrop-blur-xl bg-white/5 border-r border-white/10">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-white/10 p-4">
        <h2 className="text-lg font-semibold text-white">Chat History</h2>
        <button
          onClick={onClose}
          className="rounded-lg p-2 text-white/60 hover:bg-white/10 hover:text-white transition-all"
          aria-label="Close sidebar"
          title="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* New Chat Button */}
      <div className="p-3">
        <button
          onClick={onNewSession}
          className="flex w-full items-center gap-2 rounded-xl bg-gradient-to-r from-gray-600 to-gray-800 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-gray-500/30 transition-all hover:from-gray-500 hover:to-gray-700"
        >
          <Plus className="h-4 w-4" />
          New Chat
        </button>
      </div>

      {/* Sessions List */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {sessions.length === 0 ? (
          <div className="text-center text-white/50 text-sm py-8">
            No chat sessions yet
          </div>
        ) : (
          sessions.map((session) => (
            <div
              key={session.id}
              className={`group relative flex items-start gap-3 rounded-xl p-3 transition-all cursor-pointer ${
                activeSessionId === session.id
                  ? "bg-white/15 border border-gray-500/50"
                  : "bg-white/5 border border-white/10 hover:bg-white/10 hover:border-white/20"
              }`}
              onClick={() => onSelectSession(session.id)}
            >
              <MessageSquare
                className={`h-4 w-4 mt-0.5 flex-shrink-0 ${
                  activeSessionId === session.id
                    ? "text-gray-300"
                    : "text-white/60"
                }`}
              />
              <div className="flex-1 min-w-0">
                <p className="text-sm text-white line-clamp-2 break-words">
                  {session.title}
                </p>
                <p className="text-xs text-white/50 mt-1">
                  {new Date(session.updatedAt).toLocaleDateString()}
                </p>
                <p className="text-xs text-white/40">
                  {session.messages.length} messages
                </p>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  if (
                    confirm("Are you sure you want to delete this session?")
                  ) {
                    onDeleteSession(session.id);
                  }
                }}
                className="opacity-0 group-hover:opacity-100 rounded-lg p-1.5 text-white/60 hover:bg-red-500/20 hover:text-red-400 transition-all"
                aria-label="Delete session"
                title="Delete session"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
