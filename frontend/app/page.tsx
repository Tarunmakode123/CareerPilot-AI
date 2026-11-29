import React from "react";
import { fetchCurrentProfile, fetchDashboardSummary, fetchHealth } from "@/lib/api";
import { OverviewCards } from "@/components/dashboard/OverviewCards";
import { CandidateHero } from "@/components/dashboard/CandidateHero";
import { SkillsGrid } from "@/components/dashboard/SkillsGrid";
import { MilestoneProgress } from "@/components/dashboard/MilestoneProgress";
import { Server, Database, Sparkles, CheckCircle2 } from "lucide-react";
import { Badge } from "@/components/ui/Badge";

export const dynamic = "force-dynamic";

export default async function OverviewPage() {
  // Fetch real data from FastAPI backend
  const [profile, summary, health] = await Promise.all([
    fetchCurrentProfile(),
    fetchDashboardSummary(),
    fetchHealth(),
  ]);

  const isBackendConnected = Boolean(health);
  const dbEngine = health?.database?.engine || "PostgreSQL / SQLite";
  const geminiModel = health?.gemini_ai?.primary_model || "gemini-2.5-flash";

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* System Telemetry & Foundation Status Banner */}
      <div className="bg-white border border-slate-200/90 rounded-xl p-4 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0">
            <CheckCircle2 className="w-5 h-5" />
          </div>
          <div>
            <div className="text-sm font-bold text-slate-800 flex items-center gap-2">
              <span>Milestone 1 Active: Project Foundation Verified</span>
              <Badge variant="success">Online</Badge>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Next.js 14 App Router frontend connected to FastAPI Python backend with PostgreSQL connectivity.
            </p>
          </div>
        </div>

        {/* Live System Badges */}
        <div className="flex items-center gap-3 flex-wrap text-xs">
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-100 text-slate-700">
            <Server className="w-3.5 h-3.5 text-brand-600" />
            <span>FastAPI: {isBackendConnected ? "Connected" : "Standby"}</span>
          </div>

          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-100 text-slate-700">
            <Database className="w-3.5 h-3.5 text-blue-600" />
            <span>DB: {dbEngine}</span>
          </div>

          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-100 text-slate-700">
            <Sparkles className="w-3.5 h-3.5 text-accent-600" />
            <span>AI: {geminiModel}</span>
          </div>
        </div>
      </div>

      {/* 4 Main KPI Dashboard Cards */}
      <OverviewCards summary={summary} />

      {/* Candidate Profile Highlight */}
      <CandidateHero profile={profile} />

      {/* Declared Technical Skills Grid */}
      {profile && <SkillsGrid skills={profile.skills} />}

      {/* 6-Module Milestone Roadmap */}
      <MilestoneProgress />
    </div>
  );
}
