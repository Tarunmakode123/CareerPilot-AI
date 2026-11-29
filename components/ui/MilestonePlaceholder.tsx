import React from "react";
import Link from "next/link";
import { Clock, ArrowLeft, LucideIcon } from "lucide-react";
import { Card, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";

interface MilestonePlaceholderProps {
  moduleName: string;
  milestone: string;
  icon: LucideIcon;
  description: string;
  plannedFeatures: string[];
}

export function MilestonePlaceholder({
  moduleName,
  milestone,
  icon: Icon,
  description,
  plannedFeatures,
}: MilestonePlaceholderProps) {
  return (
    <div className="max-w-4xl mx-auto py-8 space-y-6">
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 transition-colors"
      >
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Overview Dashboard
      </Link>

      <Card className="border-slate-200/90 shadow-xs">
        <CardContent className="p-8">
          <div className="flex items-start justify-between gap-4 mb-6">
            <div className="flex items-center gap-3.5">
              <div className="w-12 h-12 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center">
                <Icon className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-slate-900 tracking-tight">{moduleName}</h2>
                <p className="text-xs text-slate-500 mt-0.5">{description}</p>
              </div>
            </div>

            <Badge variant="brand" className="gap-1.5 py-1">
              <Clock className="w-3.5 h-3.5" />
              <span>Scheduled for {milestone}</span>
            </Badge>
          </div>

          <div className="p-5 bg-slate-50 rounded-xl border border-slate-200/60 mb-6">
            <div className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-3">
              Planned Engineering Capabilities
            </div>
            <ul className="space-y-2">
              {plannedFeatures.map((feat, idx) => (
                <li key={idx} className="flex items-start gap-2 text-xs text-slate-600">
                  <span className="w-1.5 h-1.5 rounded-full bg-brand-500 mt-1.5 shrink-0" />
                  <span>{feat}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="p-4 rounded-lg bg-amber-50/60 border border-amber-200/60 text-xs text-amber-800 flex items-center justify-between">
            <span>
              <strong>Milestone-Based Execution Rule:</strong> This feature is locked until Milestone 1 is approved.
            </span>
            <Link
              href="/"
              className="text-xs font-semibold text-amber-900 underline hover:no-underline"
            >
              Return to Active Overview
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
