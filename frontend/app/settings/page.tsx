"use client";

import React, { useEffect, useState } from "react";
import { Settings as SettingsIcon, Server, Database, Sparkles, RefreshCw, CheckCircle2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { fetchHealth } from "@/lib/api";
import { HealthStatus } from "@/types";

export default function SettingsPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(false);

  const loadHealth = async () => {
    setLoading(true);
    const data = await fetchHealth();
    setHealth(data);
    setLoading(false);
  };

  useEffect(() => {
    loadHealth();
  }, []);

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      <div>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">System Configuration & Health</h2>
        <p className="text-xs text-slate-500">
          Verify backend connectivity, database status, and Google Gemini AI provider settings.
        </p>
      </div>

      {/* Backend & AI Telemetry Card */}
      <Card className="border-slate-200/90 shadow-xs">
        <CardHeader>
          <div className="flex items-center gap-2">
            <Server className="w-4 h-4 text-brand-600" />
            <CardTitle>Connected Architecture Telemetry</CardTitle>
          </div>
          <Button variant="outline" size="sm" onClick={loadHealth} isLoading={loading}>
            <RefreshCw className="w-3.5 h-3.5 mr-1.5" /> Refresh Telemetry
          </Button>
        </CardHeader>
        <CardContent className="p-6 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* 1. FastAPI */}
            <div className="p-4 rounded-xl border border-slate-200/80 bg-slate-50">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold text-slate-500 uppercase">FastAPI Backend</span>
                <Badge variant={health ? "success" : "danger"}>
                  {health ? "Online" : "Offline"}
                </Badge>
              </div>
              <div className="text-sm font-bold text-slate-800">
                {health?.project_name || "CareerPilot AI"}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                Version: {health?.version || "0.1.0"} • Env: {health?.environment || "development"}
              </div>
            </div>

            {/* 2. Database */}
            <div className="p-4 rounded-xl border border-slate-200/80 bg-slate-50">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold text-slate-500 uppercase">Database</span>
                <Badge variant={health?.database.connected ? "success" : "warning"}>
                  {health?.database.connected ? "Connected" : "Disconnected"}
                </Badge>
              </div>
              <div className="text-sm font-bold text-slate-800">
                {health?.database.engine || "PostgreSQL / SQLite"}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                Schema: Initialized with Candidate Models
              </div>
            </div>

            {/* 3. Gemini AI */}
            <div className="p-4 rounded-xl border border-slate-200/80 bg-slate-50">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold text-slate-500 uppercase">Primary LLM</span>
                <Badge variant={health?.gemini_ai.is_configured ? "success" : "neutral"}>
                  {health?.gemini_ai.is_configured ? "API Key Configured" : "Offline Fallback"}
                </Badge>
              </div>
              <div className="text-sm font-bold text-slate-800">
                {health?.gemini_ai.primary_model || "gemini-2.5-flash"}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                Provider: {health?.gemini_ai.provider || "Google Gemini"}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Environment Instructions */}
      <Card className="border-slate-200/90 shadow-xs">
        <CardHeader>
          <div className="flex items-center gap-2">
            <SettingsIcon className="w-4 h-4 text-slate-600" />
            <CardTitle>Environment Variables Reference</CardTitle>
          </div>
          <span className="text-xs text-slate-500 font-mono">.env</span>
        </CardHeader>
        <CardContent className="p-6">
          <p className="text-xs text-slate-600 mb-3">
            CareerPilot AI reads its configuration from the root <code className="text-[11px] font-mono bg-slate-100 px-1 py-0.5 rounded">.env</code> file.
          </p>
          <pre className="p-4 bg-slate-900 text-slate-100 rounded-lg text-xs font-mono overflow-x-auto leading-relaxed">
{`# Google Gemini Configuration (Required for live agent inference)
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=text-embedding-004

# Database Configuration (PostgreSQL with SQLite fallback)
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/careerpilot_db
USE_SQLITE_FALLBACK=true

# Server Controls
HOST=0.0.0.0
PORT=8000
ENVIRONMENT=development`}
          </pre>
        </CardContent>
      </Card>
    </div>
  );
}
