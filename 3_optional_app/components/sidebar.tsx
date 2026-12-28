"use client";

import { MessageSquare, LayoutDashboard, Building2 } from "lucide-react";

interface SidebarProps {
  activeView: "chat" | "dashboard";
  setActiveView: (view: "chat" | "dashboard") => void;
}

export function Sidebar({ activeView, setActiveView }: SidebarProps) {
  return (
    <aside className="w-64 border-r border-border bg-card flex flex-col">
      <div className="p-6 border-b border-border">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl gradient-bg flex items-center justify-center">
            <Building2 className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="font-bold text-sm">Workforce Planning</h1>
            <p className="text-xs text-muted-foreground">Planning Explorer</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-2">
        <button
          onClick={() => setActiveView("chat")}
          className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
            activeView === "chat"
              ? "gradient-bg text-white shadow-lg shadow-purple-500/25"
              : "hover:bg-secondary text-foreground"
          }`}
        >
          <MessageSquare className="w-4 h-4" />
          Ask Questions
        </button>
        <button
          onClick={() => setActiveView("dashboard")}
          className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
            activeView === "dashboard"
              ? "gradient-bg text-white shadow-lg shadow-purple-500/25"
              : "hover:bg-secondary text-foreground"
          }`}
        >
          <LayoutDashboard className="w-4 h-4" />
          Dashboard
        </button>
      </nav>

      <div className="p-4 border-t border-border">
        <div className="glass-card rounded-xl p-4">
          <p className="text-xs text-muted-foreground mb-1">Powered by</p>
          <p className="text-sm font-semibold gradient-text">Snowflake Cortex</p>
          <p className="text-xs text-muted-foreground mt-1">21 tables • Semantic View</p>
        </div>
      </div>
    </aside>
  );
}
