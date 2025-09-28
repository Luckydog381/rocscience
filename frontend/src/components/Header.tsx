"use client";

import { useState } from "react";
import { Settings, MessageSquare, Database, Bot } from "lucide-react";

export function Header() {
  const [showSettings, setShowSettings] = useState(false);

  return (
    <header className="border-b bg-white/50 backdrop-blur-sm">
      <div className="max-w-4xl mx-auto px-4 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <Bot className="h-8 w-8 text-blue-600" />
            <div>
              <h1 className="text-xl font-semibold text-gray-900">
                Rocscience AI Assistant
              </h1>
              <p className="text-sm text-gray-500">
                Geotechnical Engineering Helper
              </p>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setShowSettings(!showSettings)}
              className="p-2 rounded-lg hover:bg-gray-100 transition-colors"
              title="Settings"
            >
              <Settings className="h-5 w-5 text-gray-600" />
            </button>
          </div>
        </div>
        
        {showSettings && (
          <div className="mt-3 p-3 bg-gray-50 rounded-lg">
            <div className="flex items-center space-x-4 text-sm text-gray-600">
              <div className="flex items-center space-x-1">
                <MessageSquare className="h-4 w-4" />
                <span>Chat with AI</span>
              </div>
              <div className="flex items-center space-x-1">
                <Database className="h-4 w-4" />
                <span>RAG Enabled</span>
              </div>
              <div className="flex items-center space-x-1">
                <Bot className="h-4 w-4" />
                <span>Tools Available</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </header>
  );
}