"use client";

import ChatMessage, { type ChatMsg } from "@/components/ai-chat/chat-message";
import Button from "@/components/ui/button";
import { chatStream } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Send, Sparkles } from "lucide-react";
import { useCallback, useRef, useState } from "react";

export default function ChatPanel({
  reportId,
  reportName,
}: {
  reportId: string | null;
  reportName?: string;
}) {
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: "assistant",
      content:
        "I'm your clinical intelligence co-pilot. Ask about lab results, risks, patterns, or recommendations. I use RAG over your indexed reports when a report is selected.",
    },
  ]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  const scrollDown = useCallback(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  const send = useCallback(async () => {
    const text = input.trim();
    if (!text || streaming) return;

    const userMsg: ChatMsg = { role: "user", content: text };
    const history = messages.map((m) => ({ role: m.role, content: m.content }));

    setMessages((m) => [...m, userMsg]);
    setInput("");
    setStreaming(true);

    let assistantText = "";
    setMessages((m) => [...m, { role: "assistant", content: "" }]);

    await chatStream(
      text,
      reportId,
      history,
      (token) => {
        assistantText += token;
        setMessages((m) => {
          const copy = [...m];
          copy[copy.length - 1] = { role: "assistant", content: assistantText };
          return copy;
        });
        scrollDown();
      },
      () => setStreaming(false),
      (err) => {
        setMessages((m) => [
          ...m.slice(0, -1),
          { role: "assistant", content: `Error: ${err}` },
        ]);
        setStreaming(false);
      },
    );
  }, [input, streaming, messages, reportId, scrollDown]);

  return (
    <div className="flex flex-col h-[calc(100vh-180px)] min-h-[480px] holographic-card rounded-3xl overflow-hidden">
      <div className="px-5 py-4 border-b border-white/10 bg-white/5">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-cyan-300" />
          <span className="text-sm font-medium">AI Doctor Assistant</span>
        </div>
        {reportId ? (
          <p className="text-xs text-slate-500 mt-1 truncate">
            Context: {reportName ?? reportId}
          </p>
        ) : (
          <p className="text-xs text-amber-400/80 mt-1">
            Select a report from Lab Analysis for grounded answers
          </p>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-4">
        {messages.map((m, i) => (
          <ChatMessage key={i} msg={m} />
        ))}
        <div ref={endRef} />
      </div>

      <div className="p-4 border-t border-white/10 bg-black/20">
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && void send()}
            placeholder="Ask about lab results, risks, or clinical patterns…"
            disabled={streaming}
            className={cn(
              "flex-1 rounded-2xl bg-white/5 ring-1 ring-white/10 px-4 py-3 text-sm",
              "placeholder:text-slate-500 focus:outline-none focus:ring-cyan-500/40",
            )}
          />
          <Button onClick={() => void send()} loading={streaming} disabled={!input.trim()}>
            <Send className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
