"use client";

import { cn } from "@/lib/utils";
import { Bot, User } from "lucide-react";

export type ChatMsg = {
  role: "user" | "assistant";
  content: string;
};

export default function ChatMessage({ msg }: { msg: ChatMsg }) {
  const isUser = msg.role === "user";

  return (
    <div
      className={cn(
        "flex gap-3",
        isUser ? "flex-row-reverse" : "flex-row",
      )}
    >
      <div
        className={cn(
          "flex-shrink-0 p-2 rounded-xl ring-1",
          isUser
            ? "bg-violet-500/20 ring-violet-500/25"
            : "bg-cyan-500/15 ring-cyan-500/20",
        )}
      >
        {isUser ? (
          <User className="h-4 w-4 text-violet-200" />
        ) : (
          <Bot className="h-4 w-4 text-cyan-200" />
        )}
      </div>
      <div
        className={cn(
          "max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed",
          isUser
            ? "bg-violet-500/15 ring-1 ring-violet-500/20 text-slate-100"
            : "bg-white/5 ring-1 ring-white/10 text-slate-200",
        )}
      >
        <div className="whitespace-pre-wrap">{msg.content}</div>
      </div>
    </div>
  );
}
