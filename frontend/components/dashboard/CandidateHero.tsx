import React from "react";
import Link from "next/link";
import { User, MapPin, Briefcase, Github, ArrowRight, ShieldAlert } from "lucide-react";
import { Card, CardContent } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { CandidateProfile } from "@/types";

interface CandidateHeroProps {
  profile: CandidateProfile | null;
}

export function CandidateHero({ profile }: CandidateHeroProps) {
  if (!profile) return null;

  return (
    <Card className="border-slate-200/90 shadow-xs">
      <CardContent className="p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          {/* Avatar and Info */}
          <div className="flex items-start gap-4">
            <div className="w-14 h-14 rounded-xl bg-gradient-to-tr from-brand-600 to-accent-500 text-white font-bold text-xl flex items-center justify-center shadow-sm shrink-0">
              {profile.full_name
                .split(" ")
                .map((n) => n[0])
                .join("")}
            </div>

            <div>
              <div className="flex items-center gap-3 flex-wrap">
                <h2 className="text-xl font-bold text-slate-900 tracking-tight">{profile.full_name}</h2>
                <Badge variant="brand">{profile.experience_level}</Badge>
                {profile.github_username && (
                  <Badge variant="neutral" className="gap-1">
                    <Github className="w-3 h-3" />
                    <span>@{profile.github_username}</span>
                  </Badge>
                )}
              </div>

              <div className="flex items-center gap-4 text-xs text-slate-500 mt-1.5 flex-wrap">
                <span className="flex items-center gap-1">
                  <Briefcase className="w-3.5 h-3.5 text-slate-400" />
                  {profile.current_title || "Software Engineer"}
                </span>
                <span className="flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5 text-slate-400" />
                  {profile.location || "Remote"}
                </span>
                <span className="text-slate-400">•</span>
                <span>{profile.years_of_experience} Years Experience</span>
              </div>

              {profile.bio && (
                <p className="text-xs text-slate-600 mt-2 max-w-2xl leading-relaxed">
                  {profile.bio}
                </p>
              )}
            </div>
          </div>

          {/* Quick Action Button */}
          <div className="flex items-center gap-3 shrink-0">
            <Link
              href="/profile"
              className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-lg bg-slate-900 text-white hover:bg-slate-800 transition-colors shadow-xs"
            >
              <span>View & Edit Profile</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>

        {/* Milestone 1 Notice Banner */}
        <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500 flex-wrap gap-2">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span>Database record ID: <code className="text-[11px] font-mono text-slate-700 bg-slate-100 px-1 py-0.5 rounded">{profile.id}</code></span>
          </div>
          <span className="text-slate-400 italic">
            Milestone 1 Foundation: Real PostgreSQL / SQLite candidate profile loaded.
          </span>
        </div>
      </CardContent>
    </Card>
  );
}
