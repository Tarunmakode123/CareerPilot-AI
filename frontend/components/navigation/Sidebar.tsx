"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Compass,
  User,
  GitCompare,
  Map,
  CheckSquare,
  Mic,
  Award,
  Briefcase,
  Send,
  Settings,
  Sparkles,
  Server,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface NavItem {
  name: string;
  href: string;
  icon: React.ElementType;
  badge?: string;
  milestone?: string;
}

const navSections = [
  {
    title: "Intelligence & Profile",
    items: [
      { name: "Overview", href: "/", icon: Compass },
      { name: "My Career Profile", href: "/profile", icon: User },
      { name: "Skill Gap Analysis", href: "/skill-gap", icon: GitCompare, milestone: "M2" },
    ],
  },
  {
    title: "Prep & Simulation",
    items: [
      { name: "Preparation Roadmap", href: "/roadmap", icon: Map, milestone: "M3" },
      { name: "Assessments", href: "/assessments", icon: CheckSquare, milestone: "M3" },
      { name: "Mock Interviews", href: "/interviews", icon: Mic, milestone: "M4" },
      { name: "Readiness Report", href: "/readiness", icon: Award, milestone: "M5" },
    ],
  },
  {
    title: "Applications",
    items: [
      { name: "Find Jobs", href: "/jobs", icon: Briefcase, milestone: "M6" },
      { name: "My Applications", href: "/applications", icon: Send, milestone: "M6" },
    ],
  },
  {
    title: "Preferences",
    items: [{ name: "Settings", href: "/settings", icon: Settings }],
  },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 bg-white border-r border-slate-200/80 flex flex-col h-screen sticky top-0 select-none z-30">
      {/* Brand Header */}
      <div className="h-16 flex items-center px-6 border-b border-slate-100 gap-3">
        <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-brand-600 to-accent-500 flex items-center justify-center text-white shadow-sm">
          <Sparkles className="w-5 h-5" />
        </div>
        <div>
          <div className="font-bold text-slate-900 tracking-tight text-base leading-none">CareerPilot</div>
          <div className="text-[11px] font-medium text-slate-500 mt-0.5 tracking-wider uppercase">AI Agent System</div>
        </div>
      </div>

      {/* Navigation Links */}
      <div className="flex-1 overflow-y-auto px-4 py-5 space-y-6">
        {navSections.map((section) => (
          <div key={section.title}>
            <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider px-3 mb-2">
              {section.title}
            </div>
            <nav className="space-y-1">
              {section.items.map((item) => {
                const isActive = pathname === item.href;
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      "flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-all group",
                      isActive
                        ? "bg-brand-50 text-brand-700 shadow-xs"
                        : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
                    )}
                  >
                    <div className="flex items-center gap-3">
                      <Icon
                        className={cn(
                          "w-4 h-4 transition-colors",
                          isActive ? "text-brand-600" : "text-slate-400 group-hover:text-slate-600"
                        )}
                      />
                      <span>{item.name}</span>
                    </div>

                    {item.milestone && (
                      <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-slate-100 text-slate-500">
                        {item.milestone}
                      </span>
                    )}
                  </Link>
                );
              })}
            </nav>
          </div>
        ))}
      </div>

      {/* System Telemetry Pill */}
      <div className="p-4 border-t border-slate-100 bg-slate-50/60">
        <div className="p-3 bg-white rounded-lg border border-slate-200/80 shadow-xs">
          <div className="flex items-center justify-between text-xs mb-1.5">
            <span className="font-medium text-slate-700 flex items-center gap-1.5">
              <Server className="w-3.5 h-3.5 text-brand-500" />
              Engine Status
            </span>
            <span className="flex items-center gap-1 text-[11px] font-medium text-emerald-600">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
              FastAPI v0.1
            </span>
          </div>
          <div className="text-[11px] text-slate-500">
            LLM: <strong className="text-slate-700">Google Gemini</strong>
          </div>
          <div className="text-[11px] text-slate-500">
            Orchestration: <strong className="text-slate-700">LangGraph 0.2</strong>
          </div>
        </div>
      </div>
    </aside>
  );
}
