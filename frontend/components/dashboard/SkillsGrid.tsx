import React from "react";
import { Code, CheckCircle, HelpCircle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Skill } from "@/types";

interface SkillsGridProps {
  skills: Skill[];
}

export function SkillsGrid({ skills }: SkillsGridProps) {
  return (
    <Card className="border-slate-200/90 shadow-xs">
      <CardHeader>
        <div className="flex items-center gap-2">
          <Code className="w-4 h-4 text-emerald-600" />
          <CardTitle>Declared Technical Skills Inventory ({skills.length})</CardTitle>
        </div>
        <span className="text-xs text-slate-500 font-medium">Synced from Database</span>
      </CardHeader>
      <CardContent className="p-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {skills.map((s) => (
            <div
              key={s.id}
              className="p-3 rounded-lg border border-slate-200/80 bg-slate-50/50 hover:bg-white hover:border-slate-300 transition-all flex flex-col justify-between"
            >
              <div className="flex items-center justify-between gap-2 mb-1.5">
                <span className="font-semibold text-sm text-slate-900">{s.name}</span>
                <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-slate-200/70 text-slate-700">
                  {s.proficiency}
                </span>
              </div>

              <div className="flex items-center justify-between text-xs text-slate-500 pt-1 border-t border-slate-200/50">
                <span className="text-[11px] text-slate-400">{s.category}</span>
                {s.is_verified_github ? (
                  <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-600">
                    <CheckCircle className="w-3 h-3" />
                    Verified
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-[11px] text-slate-400" title="Will be audited via GitHub in Milestone 2">
                    <HelpCircle className="w-3 h-3" />
                    Pending Proof
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
