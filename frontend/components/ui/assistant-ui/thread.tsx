"use client";

import {
  ComposerPrimitive,
  MessagePrimitive,
  ThreadPrimitive,
} from "@assistant-ui/react";
import { Send, User, Sparkles } from "lucide-react";
import { forwardRef, type FC } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export const Thread: FC = () => {
  return (
    <ThreadPrimitive.Root className="flex h-full flex-col">
      <ThreadPrimitive.Viewport className="flex-1 overflow-y-auto px-4 pt-8">
        <ThreadPrimitive.Empty>
          <div className="flex h-full flex-col items-center justify-center gap-4">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-cyan-500 to-purple-500">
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
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-purple-500 shadow-lg shadow-blue-500/30">
          <User className="h-5 w-5 text-white" />
        </div>
        <div className="rounded-2xl rounded-tr-sm bg-gradient-to-br from-blue-600/90 to-purple-600/90 px-4 py-3 shadow-lg backdrop-blur-sm">
          <div className="text-white text-sm leading-relaxed">
            <MessagePrimitive.Content />
          </div>
        </div>
      </div>
    </MessagePrimitive.Root>
  );
};

const AssistantMessage: FC = () => {
  return (
    <MessagePrimitive.Root className="group mb-6 flex justify-start">
      <div className="flex max-w-[80%] gap-3">
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-cyan-500 to-purple-500 shadow-lg shadow-cyan-500/30">
          <Sparkles className="h-5 w-5 text-white" />
        </div>
        <div className="rounded-2xl rounded-tl-sm bg-white/10 backdrop-blur-md px-4 py-3 shadow-lg border border-white/10">
          <MessagePrimitive.Content
            components={{
              Text: (props: any) => {
                const text = props.text || props.part?.text || "";
                return (
                  <div className="prose prose-invert prose-sm max-w-none
                    prose-p:my-2 prose-p:leading-relaxed prose-p:text-white/90
                    prose-ul:my-2 prose-ul:list-disc prose-ul:pl-4
                    prose-ol:my-2 prose-ol:list-decimal prose-ol:pl-4
                    prose-li:my-1 prose-li:text-white/90
                    prose-strong:text-cyan-300 prose-strong:font-semibold
                    prose-em:text-purple-300 prose-em:italic
                    prose-code:text-cyan-400 prose-code:bg-black/30 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-code:text-xs
                    prose-pre:bg-black/50 prose-pre:border prose-pre:border-white/10 prose-pre:rounded-lg prose-pre:p-3
                    prose-a:text-cyan-400 prose-a:underline prose-a:decoration-cyan-400/30 hover:prose-a:decoration-cyan-400
                    text-white/90">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {String(text)}
                    </ReactMarkdown>
                  </div>
                );
              },
            }}
          />
        </div>
      </div>
    </MessagePrimitive.Root>
  );
};

const Composer: FC = () => {
  return (
    <ComposerPrimitive.Root className="flex w-full items-end gap-2 rounded-2xl border border-white/10 bg-white/5 backdrop-blur-xl p-2 transition-all focus-within:border-purple-500/50">
      <ComposerPrimitive.Input
        autoFocus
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
        className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-r from-cyan-500 to-purple-500 text-white transition-all hover:from-cyan-400 hover:to-purple-400 disabled:from-gray-600 disabled:to-gray-600 disabled:cursor-not-allowed"
      >
        <Send className="h-5 w-5" />
      </button>
    </ComposerPrimitive.Send>
  );
});
ComposerSend.displayName = "ComposerSend";
