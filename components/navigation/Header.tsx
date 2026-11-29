"use client";

import React from "react";
import { Search, Bell, ShieldCheck, Github } from "lucide-react";
import { Badge } from "@/components/ui/Badge";

interface HeaderProps {
  title?: string;
  subtitle?: string;
  candidateName?: string;
}

export function Header({
  title = "Overview Dashboard",
  subtitle = "Welcome to CareerPilot AI - Milestone 1 Foundation Active",
  candidateName = "Alex Mercer",
}: HeaderProps) {
  return (
    <header className="h-16 bg-white border-b border-slate-200/80 px-8 flex items-center justify-between sticky top-0 z-20">
      {/* Title & Subtitle */}
      <div>
        <h1 className="text-lg font-bold text-slate-900 leading-tight">{title}</h1>
        <p className="text-xs text-slate-500">{subtitle}</p>
      </div>

      {/* Action Area & Profile */}
      <div className="flex items-center gap-4">
        {/* Environment Badge */}
        <Badge variant="brand" className="hidden sm:inline-flex gap-1.5 py-1">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Milestone 1 Active</span>
        </Badge>

        <a
          href="https://github.com"
          target="_blank"
          rel="noreferrer"
          className="p-2 text-slate-500 hover:text-slate-800 hover:bg-slate-100 rounded-lg transition-colors"
          title="GitHub Integration"
        >
          <Github className="w-4 h-4" />
        </a>

        {/* User Pill */}
        <div className="flex items-center gap-2.5 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-brand-100 border border-brand-200 text-brand-800 font-semibold text-xs flex items-center justify-center">
            {candidateName.split(" ").map((n) => n[0]).join("")}
          </div>
          <div className="hidden md:block text-left">
            <div className="text-xs font-semibold text-slate-800 leading-none">{candidateName}</div>
            <div className="text-[10px] text-slate-500 mt-0.5">Candidate Active</div>
          </div>
        </div>
      </div>
    </header>
  );
}
