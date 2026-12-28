"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Sparkles, Loader2, ChevronDown, ChevronRight } from "lucide-react";
import type { ChatResult } from "@/app/page";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sql?: string;
  data?: Record<string, unknown>[];
  columns?: string[];
  loading?: boolean;
}

interface ChatViewProps {
  onResult?: (result: ChatResult) => void;
}

export function ChatView({ onResult }: ChatViewProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch("/api/chat")
      .then((r) => r.json())
      .then((d) => setSuggestions(d.suggestions || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage(question: string) {
    if (!question.trim() || loading) return;
    setInput("");
    setLoading(true);

    const userMsg: Message = { id: Date.now().toString(), role: "user", content: question };
    const assistantId = (Date.now() + 1).toString();
    setMessages((prev) => [...prev, userMsg, { id: assistantId, role: "assistant", content: "", loading: true }]);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await res.json();

      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? {
                ...m,
                loading: false,
                content: data.answer || data.error || (data.data ? `Here are the results (${data.data.length} records)` : "I couldn't find an answer to that question."),
                sql: data.sql,
                data: data.data,
                columns: data.columns,
              }
            : m
        )
      );

      if (data.data && data.columns && onResult) {
        onResult({
          question,
          answer: data.answer,
          sql: data.sql,
          data: data.data,
          columns: data.columns,
          timestamp: Date.now(),
        });
      }
    } catch (err) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId ? { ...m, loading: false, content: "Something went wrong. Please try again." } : m
        )
      );
    }
    setLoading(false);
  }

  function formatValue(val: unknown): string {
    if (val === null || val === undefined) return "—";
    if (typeof val === "number") return val.toLocaleString();
    return String(val);
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex-1 overflow-y-auto p-5 space-y-4">
        {messages.length === 0 && (
          <div className="animate-fade-in">
            <div className="text-center mb-6 pt-4">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-[#003c71] to-[#0153cc] flex items-center justify-center mx-auto mb-4 shadow-lg shadow-[#003c71]/20">
                <Sparkles className="w-7 h-7 text-white" />
              </div>
              <h3 className="text-base font-semibold text-[#003c71]">Ask a question</h3>
              <p className="text-xs text-muted-foreground mt-1 max-w-[260px] mx-auto leading-relaxed">
                I can analyze headcount, attrition, compensation, and recruiting data across all divisions and locations.
              </p>
            </div>
            <div className="space-y-2">
              <p className="text-[10px] font-medium text-muted-foreground uppercase tracking-wider px-1">Suggested questions</p>
              {suggestions.map((s, i) => (
                <button
                  key={i}
                  onClick={() => sendMessage(s)}
                  className="w-full text-left p-3 rounded-lg border border-border hover:border-[#0153cc]/40 hover:bg-[#f7f8fa] transition-all text-[13px] text-[#1a2332] leading-relaxed"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"} animate-fade-in`}>
            <div
              className={`max-w-[88%] rounded-xl p-3.5 ${
                msg.role === "user"
                  ? "bg-[#003c71] text-white"
                  : "bg-[#f7f8fa] border border-border"
              }`}
            >
              {msg.loading ? (
                <div className="flex items-center gap-2.5 py-1">
                  <Loader2 className="w-4 h-4 animate-spin text-[#0153cc]" />
                  <span className="text-sm text-muted-foreground">Thinking...</span>
                </div>
              ) : (
                <>
                  <p className="text-[13px] leading-relaxed whitespace-pre-wrap">{msg.content}</p>
                  {(msg.sql || (msg.data && msg.data.length > 0)) && (
                    <div className="mt-2.5 pt-2.5 border-t border-border/50">
                      <button
                        onClick={() => setExpanded((p) => ({ ...p, [msg.id]: !p[msg.id] }))}
                        className="flex items-center gap-1.5 text-[11px] font-medium text-muted-foreground hover:text-[#0153cc] transition-colors"
                      >
                        {expanded[msg.id] ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                        {msg.data ? `View details (${msg.data.length} records)` : "View query"}
                      </button>
                      {expanded[msg.id] && (
                        <div className="mt-2 space-y-2">
                          {msg.sql && (
                            <pre className="p-2.5 bg-white rounded-lg text-[10px] overflow-x-auto border border-border leading-relaxed font-mono text-muted-foreground">
                              {msg.sql}
                            </pre>
                          )}
                          {msg.data && msg.columns && (
                            <div className="overflow-x-auto rounded-lg border border-border">
                              <table className="w-full text-[10px]">
                                <thead>
                                  <tr className="bg-white border-b border-border">
                                    {msg.columns.map((col) => (
                                      <th key={col} className="px-2.5 py-2 text-left font-semibold text-[#003c71]">{col}</th>
                                    ))}
                                  </tr>
                                </thead>
                                <tbody>
                                  {msg.data.slice(0, 8).map((row, i) => (
                                    <tr key={i} className="border-t border-border/50">
                                      {msg.columns!.map((col) => (
                                        <td key={col} className="px-2.5 py-1.5 text-muted-foreground">{formatValue(row[col])}</td>
                                      ))}
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                              {msg.data.length > 8 && (
                                <p className="text-[10px] text-muted-foreground py-1.5 text-center border-t border-border/50">
                                  +{msg.data.length - 8} more records
                                </p>
                              )}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      <div className="border-t border-border p-4 bg-white">
        <div className="flex items-center gap-2.5">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && sendMessage(input)}
            placeholder="Ask a question..."
            className="flex-1 px-4 py-2.5 rounded-lg border border-border bg-[#f7f8fa] focus:outline-none focus:ring-2 focus:ring-[#0153cc]/20 focus:border-[#0153cc]/40 focus:bg-white text-sm transition-all"
            disabled={loading}
          />
          <button
            onClick={() => sendMessage(input)}
            disabled={loading || !input.trim()}
            className="p-2.5 rounded-lg bg-[#003c71] text-white disabled:opacity-40 hover:bg-[#012955] transition-all shadow-sm"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
