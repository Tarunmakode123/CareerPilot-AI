import React from "react";
import { CheckCircle2, Circle, Clock, ArrowRight, Layers } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";

const milestones = [
  {
    id: "M1",
    title: "Project Foundation",
    description: "Next.js App Router, FastAPI backend, PostgreSQL database, Gemini AI layer, Docker, and Health API.",
    status: "completed",
    tag: "Active Now",
  },
  {
    id: "M2",
    title: "Career Intelligence & Gap Audit",
    description: "Live job posting scraping via Playwright, GitHub commit auditing, and honest skill gap calculation.",
    status: "next",
    tag: "Next Milestone",
  },
  {
    id: "M3",
    title: "Roadmap & Practical Assessment",
    description: "Personalized learning roadmap, project challenges, and automated code review with feedback.",
    status: "pending",
    tag: "Planned",
  },
  {
    id: "M4",
    title: "Technical Interview Simulation",
    description: "LangGraph stateful adaptive interrogator probing deep architecture and systems decisions.",
    status: "pending",
    tag: "Planned",
  },
  {
    id: "M5",
    title: "Evidence-Based Job Readiness",
    description: "Deterministic Readiness Index (0-100%) and verified candidate engineering evidence dossier.",
    status: "pending",
    tag: "Planned",
  },
  {
    id: "M6",
    title: "Job Discovery & Auto-Application",
    description: "Targeted portal application pre-fill with human-in-the-loop review and SQLite pipeline tracking.",
    status: "pending",
    tag: "Planned",
  },
];

export function MilestoneProgress() {
  return (
    <Card className="border-slate-200/90 shadow-xs">
      <CardHeader>
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-brand-600" />
          <CardTitle>CareerPilot AI Architecture & Milestone Progression</CardTitle>
        </div>
        <Badge variant="brand">Incremental Development</Badge>
      </CardHeader>
      <CardContent className="p-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {milestones.map((m) => {
            const isCompleted = m.status === "completed";
            const isNext = m.status === "next";

            return (
              <div
                key={m.id}
                className={`p-4 rounded-xl border transition-all ${
                  isCompleted
                    ? "bg-emerald-50/40 border-emerald-200"
                    : isNext
                    ? "bg-brand-50/40 border-brand-300 ring-1 ring-brand-200"
                    : "bg-white border-slate-200/80 opacity-75"
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold px-2 py-0.5 rounded bg-white border text-slate-700 shadow-2xs">
                    {m.id}
                  </span>
                  {isCompleted ? (
                    <span className="flex items-center gap-1 text-xs font-semibold text-emerald-700">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Completed
                    </span>
                  ) : isNext ? (
                    <span className="flex items-center gap-1 text-xs font-semibold text-brand-700">
                      <Clock className="w-3.5 h-3.5" />
                      Next Focus
                    </span>
                  ) : (
                    <span className="flex items-center gap-1 text-xs text-slate-400">
                      <Circle className="w-3.5 h-3.5" />
                      Pending
                    </span>
                  )}
                </div>

                <div className="font-semibold text-sm text-slate-900 mb-1">{m.title}</div>
                <p className="text-xs text-slate-500 leading-relaxed mb-3">{m.description}</p>

                <div className="pt-2 border-t border-slate-200/60 flex items-center justify-between text-[11px]">
                  <span className="text-slate-400">{m.tag}</span>
                  {isCompleted && (
                    <span className="text-emerald-700 font-medium">Verified & Tested ✓</span>
                  )}
                  {isNext && (
                    <span className="text-brand-700 font-medium flex items-center gap-1">
                      Ready for M2 Approval <ArrowRight className="w-3 h-3" />
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}
