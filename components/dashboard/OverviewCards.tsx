import React from "react";
import { Award, Briefcase, Code, CheckCircle2 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/Card";
import { Progress } from "@/components/ui/Progress";
import { DashboardSummary } from "@/types";

interface OverviewCardsProps {
  summary: DashboardSummary | null;
}

export function OverviewCards({ summary }: OverviewCardsProps) {
  const readiness = summary?.readiness_score ?? 0;
  const targetRole = summary?.target_role || "AI Systems Engineer";
  const expLevel = summary?.experience_level || "Junior (1-3y)";
  const totalSkills = summary?.total_skills ?? 0;
  const verifiedSkills = summary?.verified_skills ?? 0;
  const completion = summary?.completion_percentage ?? 0;

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
      {/* 1. Readiness Score */}
      <Card className="relative overflow-hidden border-brand-100">
        <div className="absolute top-0 right-0 w-24 h-24 bg-brand-50/70 rounded-bl-full pointer-events-none" />
        <CardContent className="p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Job Readiness</span>
            <div className="w-8 h-8 rounded-lg bg-brand-50 flex items-center justify-center text-brand-600">
              <Award className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-baseline gap-2 mb-2">
            <span className="text-3xl font-extrabold text-slate-900 tracking-tight">{readiness}%</span>
            <span className="text-xs text-slate-400 font-medium">Verified Index</span>
          </div>
          <Progress value={readiness} className="mb-2" />
          <p className="text-[11px] text-slate-500">
            {readiness === 0
              ? "Baseline set. Awaiting Milestone 3-5 assessment rounds."
              : "Calculated from verified GitHub code and mock interviews."}
          </p>
        </CardContent>
      </Card>

      {/* 2. Target Role & Persona */}
      <Card className="relative overflow-hidden border-accent-100">
        <div className="absolute top-0 right-0 w-24 h-24 bg-accent-50/70 rounded-bl-full pointer-events-none" />
        <CardContent className="p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Target Objective</span>
            <div className="w-8 h-8 rounded-lg bg-accent-50 flex items-center justify-center text-accent-600">
              <Briefcase className="w-4 h-4" />
            </div>
          </div>
          <div className="font-bold text-slate-800 text-lg leading-tight truncate mb-1" title={targetRole}>
            {targetRole}
          </div>
          <div className="text-xs text-brand-600 font-medium mb-2">{expLevel} Persona</div>
          <p className="text-[11px] text-slate-500">Requirements mapped dynamically in Milestone 2 gap audit.</p>
        </CardContent>
      </Card>

      {/* 3. Declared Skills */}
      <Card className="border-slate-200/80">
        <CardContent className="p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Skills Inventory</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-50 flex items-center justify-center text-emerald-600">
              <Code className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-baseline gap-2 mb-1">
            <span className="text-3xl font-extrabold text-slate-900 tracking-tight">{totalSkills}</span>
            <span className="text-xs text-slate-500">Declared Competencies</span>
          </div>
          <div className="flex items-center gap-1.5 text-xs text-slate-600 mb-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span>{verifiedSkills} GitHub Verified</span>
          </div>
          <p className="text-[11px] text-slate-500">Automated GitHub commit auditor activates in Milestone 2.</p>
        </CardContent>
      </Card>

      {/* 4. Profile Completeness */}
      <Card className="border-slate-200/80">
        <CardContent className="p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Profile Completeness</span>
            <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center text-slate-600">
              <CheckCircle2 className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-baseline gap-2 mb-2">
            <span className="text-3xl font-extrabold text-slate-900 tracking-tight">{completion}%</span>
            <span className="text-xs text-slate-500">Ready for Agent Analysis</span>
          </div>
          <Progress value={completion} barColor="bg-emerald-500" className="mb-2" />
          <p className="text-[11px] text-slate-500">Profile synced with PostgreSQL foundation database.</p>
        </CardContent>
      </Card>
    </div>
  );
}
