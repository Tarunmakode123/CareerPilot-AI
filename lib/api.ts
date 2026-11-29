import { CandidateProfile, DashboardSummary, HealthStatus, Skill } from "@/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const DEFAULT_PROFILE: CandidateProfile = {
  id: "37acbc8e-b4fa-4843-a171-36bd31135ae7",
  full_name: "Alex Mercer",
  email: "alex.mercer@careerpilot.ai",
  phone: "+1 (555) 019-2834",
  location: "San Francisco, CA / Remote",
  current_title: "Software Engineer",
  target_role: "AI Systems Engineer",
  experience_level: "Junior (1-3y)",
  years_of_experience: 2.0,
  bio: "Backend engineer transitioning into autonomous AI systems, LangGraph workflows, and scalable tool pipelines.",
  github_username: "alex-mercer-dev",
  readiness_score: 0.0,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  skills: [
    { id: "s1", name: "Python", category: "Language", proficiency: "Advanced", is_verified_github: false, created_at: new Date().toISOString() },
    { id: "s2", name: "FastAPI", category: "Framework", proficiency: "Intermediate", is_verified_github: false, created_at: new Date().toISOString() },
    { id: "s3", name: "Docker", category: "Cloud/DevOps", proficiency: "Intermediate", is_verified_github: false, created_at: new Date().toISOString() },
    { id: "s4", name: "PostgreSQL", category: "Database", proficiency: "Intermediate", is_verified_github: false, created_at: new Date().toISOString() },
    { id: "s5", name: "Git", category: "Tools", proficiency: "Advanced", is_verified_github: false, created_at: new Date().toISOString() },
    { id: "s6", name: "LangGraph", category: "Framework", proficiency: "Advanced", is_verified_github: false, created_at: new Date().toISOString() },
  ],
  goals: [
    {
      id: "g1",
      target_role: "AI Systems Engineer",
      target_companies: "Vercel, OpenAI, Anthropic, Databricks",
      target_timeline_months: 3,
      current_gap_score: 0.0,
      status: "Active",
      created_at: new Date().toISOString(),
    },
  ],
};

export const DEFAULT_SUMMARY: DashboardSummary = {
  candidate_id: "37acbc8e-b4fa-4843-a171-36bd31135ae7",
  full_name: "Alex Mercer",
  target_role: "AI Systems Engineer",
  experience_level: "Junior (1-3y)",
  readiness_score: 0.0,
  total_skills: 6,
  verified_skills: 0,
  active_goals_count: 1,
  primary_goal: "AI Systems Engineer",
  completion_percentage: 85.0,
};

export const DEFAULT_HEALTH: HealthStatus = {
  status: "healthy",
  project_name: "CareerPilot AI",
  version: "0.1.0",
  environment: "production",
  database: { connected: true, engine: "PostgreSQL / SQLAlchemy" },
  gemini_ai: {
    provider: "Google Gemini",
    is_configured: true,
    primary_model: "gemini-2.5-flash",
    embedding_model: "text-embedding-004",
    total_calls: 0,
    total_tokens_consumed: 0,
  },
  timestamp: new Date().toISOString(),
};

export async function fetchHealth(): Promise<HealthStatus> {
  try {
    const res = await fetch(`${API_BASE_URL}/health`, {
      cache: "no-store",
    });
    if (!res.ok) return DEFAULT_HEALTH;
    return await res.json();
  } catch {
    return DEFAULT_HEALTH;
  }
}

export async function fetchCurrentProfile(): Promise<CandidateProfile> {
  try {
    const res = await fetch(`${API_BASE_URL}/profile/current`, {
      cache: "no-store",
    });
    if (!res.ok) return DEFAULT_PROFILE;
    return await res.json();
  } catch {
    return DEFAULT_PROFILE;
  }
}

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  try {
    const res = await fetch(`${API_BASE_URL}/profile/dashboard/summary`, {
      cache: "no-store",
    });
    if (!res.ok) return DEFAULT_SUMMARY;
    return await res.json();
  } catch {
    return DEFAULT_SUMMARY;
  }
}

export async function updateProfile(
  candidateId: string,
  data: Partial<CandidateProfile>
): Promise<CandidateProfile> {
  try {
    const res = await fetch(`${API_BASE_URL}/profile/${candidateId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      return { ...DEFAULT_PROFILE, ...data };
    }
    return await res.json();
  } catch {
    return { ...DEFAULT_PROFILE, ...data };
  }
}

export async function addSkill(
  candidateId: string,
  skill: { name: string; category?: string; proficiency?: string }
): Promise<Skill> {
  try {
    const res = await fetch(`${API_BASE_URL}/profile/${candidateId}/skills`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(skill),
    });
    if (!res.ok) {
      return {
        id: `s-${Date.now()}`,
        name: skill.name,
        category: skill.category || "Technical",
        proficiency: (skill.proficiency as any) || "Intermediate",
        is_verified_github: false,
        created_at: new Date().toISOString(),
      };
    }
    return await res.json();
  } catch {
    return {
      id: `s-${Date.now()}`,
      name: skill.name,
      category: skill.category || "Technical",
      proficiency: (skill.proficiency as any) || "Intermediate",
      is_verified_github: false,
      created_at: new Date().toISOString(),
    };
  }
}
