export interface Skill {
  id: string;
  name: string;
  category: string;
  proficiency: "Beginner" | "Intermediate" | "Advanced" | "Expert";
  is_verified_github: boolean;
  evidence_source?: string;
  created_at: string;
}

export interface CareerGoal {
  id: string;
  target_role: string;
  target_companies?: string;
  target_timeline_months: number;
  current_gap_score: number;
  status: "Active" | "In Progress" | "Achieved";
  created_at: string;
}

export interface CandidateProfile {
  id: string;
  full_name: string;
  email: string;
  phone?: string;
  location?: string;
  current_title?: string;
  target_role?: string;
  experience_level: string;
  years_of_experience: number;
  bio?: string;
  github_username?: string;
  linkedin_url?: string;
  portfolio_url?: string;
  resume_raw_text?: string;
  readiness_score: number;
  created_at: string;
  updated_at: string;
  skills: Skill[];
  goals: CareerGoal[];
}

export interface DashboardSummary {
  candidate_id?: string;
  full_name: string;
  target_role: string;
  experience_level: string;
  readiness_score: number;
  total_skills: number;
  verified_skills: number;
  active_goals_count: number;
  primary_goal?: string;
  completion_percentage: number;
}

export interface HealthStatus {
  status: "healthy" | "degraded";
  project_name: string;
  version: string;
  environment: string;
  database: {
    connected: boolean;
    engine: string;
    error?: string;
  };
  gemini_ai: {
    provider: string;
    is_configured: boolean;
    primary_model: string;
    embedding_model: string;
    total_calls: number;
    total_tokens_consumed: number;
  };
  timestamp: string;
}
