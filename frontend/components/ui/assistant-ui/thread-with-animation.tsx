"use client";

import {
  ComposerPrimitive,
  MessagePrimitive,
  ThreadPrimitive,
  useMessage,
} from "@assistant-ui/react";
import { Send, User, Sparkles, MoreHorizontal, ExternalLink } from "lucide-react";
import { forwardRef, type FC, useState, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export const Thread: FC = () => {
  return (
    <ThreadPrimitive.Root className="flex h-full flex-col">
      <ThreadPrimitive.Viewport className="flex-1 overflow-y-auto px-4 pt-8">
        <ThreadPrimitive.Empty>
          <div className="flex h-full flex-col items-center justify-center gap-4">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-gray-600 to-gray-800">
              <Sparkles className="h-8 w-8 text-white" />
            </div>
            <div className="text-center">
              <h3 className="text-xl font-semibold text-white">
                How can I help you today?
              </h3>
              <p className="text-sm text-white/60 mt-2">
                Ask questions about your uploaded documents
              </p>
            </div>
          </div>
        </ThreadPrimitive.Empty>

        <ThreadPrimitive.Messages
          components={{
            UserMessage,
            AssistantMessage,
          }}
        />
      </ThreadPrimitive.Viewport>

      <div className="sticky bottom-0 px-4 pb-4">
        <Composer />
      </div>
    </ThreadPrimitive.Root>
  );
};

const UserMessage: FC = () => {
  return (
    <MessagePrimitive.Root className="group mb-6 flex justify-end">
      <div className="flex max-w-[80%] flex-row-reverse gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-gray-600 to-gray-800 shadow-lg shadow-gray-500/30">
          <User className="h-5 w-5 text-white" />
        </div>
        <div className="rounded-2xl rounded-tr-sm bg-gradient-to-br from-gray-700/90 to-gray-800/90 px-4 py-3 shadow-lg backdrop-blur-sm">
          <div className="text-white text-[15px] leading-relaxed font-normal">
            <MessagePrimitive.Content />
          </div>
        </div>
      </div>
    </MessagePrimitive.Root>
  );
};

const AssistantMessage: FC = () => {
  const message = useMessage();
  
  // Check if message has content
  const messageText = message.content && message.content.length > 0 && 
    message.content[0].type === "text" ? (message.content[0] as any).text : "";
  const hasContent = messageText && messageText.length > 0;
  
  // Simple loading state - show when no content yet
  const [isLoading, setIsLoading] = useState(!hasContent);
  
  // State for RAG results dropdown
  const [showRagResults, setShowRagResults] = useState(false);
  
  // Get RAG results from metadata (for streaming/new messages) OR from message itself (for saved messages)
  const metadata = message.metadata as any;
  const ragResults = metadata?.custom?.ragResults || (message as any).ragResults || null;
  
  // Debug logging
  useEffect(() => {
    console.log("🔍 Message metadata:", metadata);
    console.log("📊 RAG Results:", ragResults);
    console.log("🔎 Full message object:", message);
  }, [metadata, ragResults, message]);

  // Watch for content changes to stop loading animation
  useEffect(() => {
    if (hasContent) {
      setIsLoading(false);
    }
  }, [hasContent]);

  return (
    <MessagePrimitive.Root className="group mb-6 flex justify-start">
      <div className="flex max-w-[80%] gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-gray-600 to-gray-800 shadow-lg shadow-gray-500/30">
          <Sparkles className="h-5 w-5 text-white" />
        </div>
        <div className="flex-1 space-y-3">
          {/* Show simple loading animation while waiting for response */}
          {isLoading && (
            <div className="rounded-2xl rounded-tl-sm bg-white/10 backdrop-blur-md px-4 py-3 shadow-lg border border-white/10">
              <div className="flex items-center gap-2">
                <div className="flex gap-1">
                  <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                  <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                  <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                </div>
                <span className="text-white/60 text-sm">Thinking...</span>
              </div>
            </div>
          )}
          
          {/* Show message content */}
          <div className={`rounded-2xl rounded-tl-sm bg-white/10 backdrop-blur-md px-4 py-3 shadow-lg border border-white/10 transition-opacity ${isLoading ? "opacity-0 h-0" : "opacity-100"}`}>
            <MessagePrimitive.Content
              components={{
                Text: (props: any) => {
                  const text = props.text || props.part?.text || "";
                  return (
                    <div className="prose prose-invert max-w-none
                      prose-p:my-2 prose-p:leading-relaxed prose-p:text-white/90 prose-p:text-[15px]
                      prose-ul:my-2 prose-ul:list-disc prose-ul:pl-4
                      prose-ol:my-2 prose-ol:list-decimal prose-ol:pl-4
                      prose-li:my-1 prose-li:text-white/90 prose-li:text-[15px]
                      prose-strong:text-gray-200 prose-strong:font-semibold prose-strong:text-[15px]
                      prose-em:text-gray-300 prose-em:italic prose-em:text-[15px]
                      prose-code:text-gray-300 prose-code:bg-black/30 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-code:text-[13px]
                      prose-pre:bg-black/50 prose-pre:border prose-pre:border-white/10 prose-pre:rounded-lg prose-pre:p-3 prose-pre:text-[13px]
                      prose-a:text-gray-300 prose-a:underline prose-a:decoration-gray-400/30 hover:prose-a:decoration-gray-400 prose-a:text-[15px]
                      prose-h1:text-[24px] prose-h2:text-[20px] prose-h3:text-[18px]
                      text-white/90 text-[15px] font-normal">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {String(text)}
                      </ReactMarkdown>
                    </div>
                  );
                },
              }}
            />
          </div>
          
          {/* Show RAG Results if available */}
          {ragResults && ragResults.length > 0 && (
            <div className="rounded-lg bg-white/5 backdrop-blur-md border border-white/10">
              <button
                onClick={() => setShowRagResults(!showRagResults)}
                className="w-full flex items-center justify-between px-4 py-2 text-white/70 hover:text-white/90 transition-colors"
              >
                <div className="flex items-center gap-2">
                  <MoreHorizontal className="h-4 w-4" />
                  <span className="text-sm font-medium">Search Sources ({ragResults.length})</span>
                </div>
                <svg
                  className={`h-4 w-4 transition-transform ${showRagResults ? 'rotate-180' : ''}`}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>
              
              {showRagResults && (
                <div className="px-4 pb-3 space-y-2 border-t border-white/10 pt-3">
                  {ragResults.map((result: any) => (
                    <div
                      key={result.id}
                      className="flex items-center justify-between p-2 rounded bg-white/5 hover:bg-white/10 transition-colors"
                    >
                      <div className="flex-1">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-mono text-gray-300">#{result.id}</span>
                          <span className="text-xs text-gray-400">{result.score}% match</span>
                        </div>
                        <a
                          href={result.source}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-sm text-white/80 hover:text-gray-300 transition-colors flex items-center gap-1 mt-1"
                        >
                          <span className="truncate max-w-[300px]">{result.source}</span>
                          <ExternalLink className="h-3 w-3 flex-shrink-0" />
                        </a>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </MessagePrimitive.Root>
  );
};

const Composer: FC = () => {
  return (
    <ComposerPrimitive.Root className="flex w-full items-end gap-2 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-xl p-2 transition-all focus-within:border-gray-500/50">
      <ComposerPrimitive.Input
        placeholder="Message Neural RAG..."
        rows={1}
        className="flex-1 resize-none bg-transparent px-3 py-2 text-white placeholder-white/40 outline-none"
      />
      <ComposerSend />
    </ComposerPrimitive.Root>
  );
};

const ComposerSend = forwardRef<
  HTMLButtonElement,
  React.ButtonHTMLAttributes<HTMLButtonElement>
>((props, ref) => {
  return (
    <ComposerPrimitive.Send asChild>
      <button
        {...props}
        ref={ref}
        className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-r from-gray-600 to-gray-800 text-white transition-all hover:from-gray-500 hover:to-gray-700 disabled:from-gray-700 disabled:to-gray-800 disabled:cursor-not-allowed"
      >
        <Send className="h-5 w-5" />
      </button>
    </ComposerPrimitive.Send>
  );
});
ComposerSend.displayName = "ComposerSend";
