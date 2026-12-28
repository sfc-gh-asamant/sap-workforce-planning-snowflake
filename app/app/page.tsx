"use client";

import { useState, useCallback } from "react";
import { ChatView } from "@/components/chat-view";
import { DashboardView } from "@/components/dashboard-view";
import { MessageSquare, X, Sparkles } from "lucide-react";

export interface ChatResult {
  question: string;
  answer?: string;
  sql?: string;
  data?: Record<string, unknown>[];
  columns?: string[];
  timestamp: number;
}

export default function Home() {
  const [chatOpen, setChatOpen] = useState(true);
  const [chatResults, setChatResults] = useState<ChatResult[]>([]);

  const onChatResult = useCallback((result: ChatResult) => {
    setChatResults((prev) => [result, ...prev].slice(0, 10));
  }, []);

  return (
    <div className="flex h-screen overflow-hidden">
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="h-16 brand-header flex items-center justify-between px-8 shrink-0 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-white/10 flex items-center justify-center backdrop-blur-sm">
                <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                  <path d="M3 10h14M10 3v14" stroke="white" strokeWidth="2" strokeLinecap="round"/>
                  <circle cx="10" cy="10" r="8" stroke="white" strokeWidth="1.5" fill="none"/>
                </svg>
              </div>
              <div>
                <h1 className="font-semibold text-[15px] text-white tracking-tight">Workforce Planning</h1>
                <p className="text-[11px] text-white/60">Synthetic SAP HCM demo data</p>
              </div>
            </div>
          </div>
          <button
            onClick={() => setChatOpen(!chatOpen)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium transition-all ${
              chatOpen
                ? "bg-white/15 text-white hover:bg-white/25 border border-white/20"
                : "bg-white text-[#003c71] hover:bg-white/90 shadow-sm"
            }`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            {chatOpen ? "Close Assistant" : "AI Assistant"}
          </button>
        </header>

        <main className="flex-1 overflow-auto bg-[#f7f8fa]">
          <DashboardView chatResults={chatResults} />
        </main>
      </div>

      {chatOpen && (
        <aside className="w-[400px] border-l border-border bg-white flex flex-col shrink-0 shadow-[-2px_0_8px_rgba(0,0,0,0.04)]">
          <div className="h-16 border-b border-border flex items-center justify-between px-5 shrink-0">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-[#003c71] flex items-center justify-center">
                <MessageSquare className="w-4 h-4 text-white" />
              </div>
              <div>
                <span className="font-semibold text-sm text-[#003c71]">AI Assistant</span>
                <p className="text-[10px] text-muted-foreground">Ask anything about your workforce</p>
              </div>
            </div>
            <button
              onClick={() => setChatOpen(false)}
              className="p-1.5 rounded-lg hover:bg-muted transition-colors"
            >
              <X className="w-4 h-4 text-muted-foreground" />
            </button>
          </div>
          <div className="flex-1 overflow-hidden">
            <ChatView onResult={onChatResult} />
          </div>
        </aside>
      )}
    </div>
  );
}
