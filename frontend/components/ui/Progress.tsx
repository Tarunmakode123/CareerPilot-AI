import React from "react";
import { cn } from "@/lib/utils";

interface ProgressProps {
  value: number; // 0 to 100
  max?: number;
  className?: string;
  barColor?: string;
}

export function Progress({ value, max = 100, className, barColor = "bg-brand-600" }: ProgressProps) {
  const percentage = Math.min(Math.max((value / max) * 100, 0), 100);

  return (
    <div className={cn("w-full bg-slate-100 rounded-full h-2 overflow-hidden", className)}>
      <div
        className={cn("h-full transition-all duration-500 ease-out rounded-full", barColor)}
        style={{ width: `${percentage}%` }}
      />
    </div>
  );
}
