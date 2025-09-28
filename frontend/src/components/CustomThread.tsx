"use client";

import { Thread as BaseThread } from "@/components/assistant-ui/thread";
import { MessageSourceDisplay } from "./MessageSourceDisplay";

export function CustomThread() {
  return (
    <div className="flex flex-col h-full">
      <BaseThread />
      <MessageSourceDisplay />
    </div>
  );
}