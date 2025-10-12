"use client";

import { useEffect, useState } from "react";
import { Brain, Search, Calculator, Sparkles } from "lucide-react";

interface ThinkingAnimationProps {
  stage?: "analyzing" | "searching" | "calculating" | "synthesizing";
  message?: string;
}

export function ThinkingAnimation({ stage = "analyzing", message }: ThinkingAnimationProps) {
  const [dots, setDots] = useState(1);

  useEffect(() => {
    const interval = setInterval(() => {
      setDots((prev) => (prev % 3) + 1);
    }, 500);
    return () => clearInterval(interval);
  }, []);

  const getStageConfig = () => {
    switch (stage) {
      case "searching":
        return {
          icon: Search,
          color: "from-cyan-500 to-blue-500",
          bgColor: "bg-cyan-500/10",
          borderColor: "border-cyan-500/30",
          text: message || "Searching documents",
          pulseColor: "bg-cyan-500",
        };
      case "calculating":
        return {
          icon: Calculator,
          color: "from-purple-500 to-pink-500",
          bgColor: "bg-purple-500/10",
          borderColor: "border-purple-500/30",
          text: message || "Calculating result",
          pulseColor: "bg-purple-500",
        };
      case "synthesizing":
        return {
          icon: Sparkles,
          color: "from-yellow-500 to-orange-500",
          bgColor: "bg-yellow-500/10",
          borderColor: "border-yellow-500/30",
          text: message || "Generating response",
          pulseColor: "bg-yellow-500",
        };
      default:
        return {
          icon: Brain,
          color: "from-cyan-400 to-purple-400",
          bgColor: "bg-gradient-to-r from-cyan-500/10 to-purple-500/10",
          borderColor: "border-cyan-500/30",
          text: message || "Analyzing your query",
          pulseColor: "bg-cyan-500",
        };
    }
  };

  const config = getStageConfig();
  const Icon = config.icon;

  return (
    <div className={`flex items-center gap-3 rounded-2xl ${config.bgColor} backdrop-blur-md px-4 py-3 border ${config.borderColor}`}>
      {/* Animated Icon */}
      <div className="relative">
        <div className={`absolute inset-0 bg-gradient-to-r ${config.color} rounded-full blur-md opacity-50 animate-pulse`}></div>
        <div className={`relative flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-r ${config.color}`}>
          <Icon className="h-5 w-5 text-white animate-pulse" />
        </div>
      </div>

      {/* Text and Dots */}
      <div className="flex items-center gap-2">
        <span className="text-sm text-white/90 font-medium">{config.text}</span>
        <div className="flex gap-1">
          <span className={`h-1.5 w-1.5 rounded-full ${config.pulseColor} transition-opacity ${dots >= 1 ? "opacity-100" : "opacity-30"}`}></span>
          <span className={`h-1.5 w-1.5 rounded-full ${config.pulseColor} transition-opacity ${dots >= 2 ? "opacity-100" : "opacity-30"}`}></span>
          <span className={`h-1.5 w-1.5 rounded-full ${config.pulseColor} transition-opacity ${dots >= 3 ? "opacity-100" : "opacity-30"}`}></span>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="ml-auto w-24 h-1 bg-white/10 rounded-full overflow-hidden">
        <div className={`h-full bg-gradient-to-r ${config.color} animate-progress`}></div>
      </div>

      <style jsx>{`
        @keyframes progress {
          0% {
            width: 0%;
          }
          50% {
            width: 70%;
          }
          100% {
            width: 100%;
          }
        }

        .animate-progress {
          animation: progress 2s ease-in-out infinite;
        }
      `}</style>
    </div>
  );
}

interface ToolExecutionAnimationProps {
  toolName: string;
  status: "pending" | "running" | "complete";
}

export function ToolExecutionAnimation({ toolName, status }: ToolExecutionAnimationProps) {
  const getToolConfig = () => {
    switch (toolName) {
      case "search_documents":
        return {
          icon: Search,
          label: "Searching Documents",
          color: "cyan",
        };
      case "calculate":
        return {
          icon: Calculator,
          label: "Calculating",
          color: "purple",
        };
      default:
        return {
          icon: Brain,
          label: "Processing",
          color: "blue",
        };
    }
  };

  const config = getToolConfig();
  const Icon = config.icon;

  return (
    <div className="flex items-center gap-2 text-sm">
      {/* Status Indicator */}
      <div className={`
        h-2 w-2 rounded-full
        ${status === "complete" ? `bg-${config.color}-500` : ""}
        ${status === "running" ? `bg-${config.color}-500 animate-pulse` : ""}
        ${status === "pending" ? "bg-white/30" : ""}
      `}></div>

      {/* Tool Icon */}
      <Icon className={`
        h-4 w-4
        ${status === "running" ? `text-${config.color}-400 animate-spin` : ""}
        ${status === "complete" ? `text-${config.color}-400` : ""}
        ${status === "pending" ? "text-white/40" : ""}
      `} />

      {/* Tool Label */}
      <span className={`
        ${status === "running" ? "text-white/90 font-medium" : ""}
        ${status === "complete" ? "text-white/70" : ""}
        ${status === "pending" ? "text-white/40" : ""}
      `}>
        {config.label}
      </span>

      {/* Checkmark for Complete */}
      {status === "complete" && (
        <span className={`text-${config.color}-400 text-xs`}>✓</span>
      )}
    </div>
  );
}

interface ThinkingStageIndicatorProps {
  stages: Array<{
    name: string;
    status: "pending" | "running" | "complete";
  }>;
}

export function ThinkingStageIndicator({ stages }: ThinkingStageIndicatorProps) {
  return (
    <div className="rounded-2xl bg-white/5 backdrop-blur-md px-4 py-3 border border-white/10">
      <div className="flex items-center gap-2 mb-3">
        <Brain className="h-4 w-4 text-cyan-400 animate-pulse" />
        <span className="text-sm font-medium text-white/90">Processing</span>
      </div>
      
      <div className="space-y-2">
        {stages.map((stage, index) => (
          <div key={index} className="flex items-center gap-2">
            {/* Connection Line */}
            {index > 0 && (
              <div className="absolute left-[11px] w-0.5 h-2 -mt-4 bg-white/20"></div>
            )}
            
            <ToolExecutionAnimation 
              toolName={stage.name}
              status={stage.status}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
