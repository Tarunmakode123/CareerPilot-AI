import { Send } from "lucide-react";
import { MilestonePlaceholder } from "@/components/ui/MilestonePlaceholder";

export default function ApplicationsPage() {
  return (
    <MilestonePlaceholder
      moduleName="Application Pipeline & Auto-Submission"
      milestone="Milestone 6"
      icon={Send}
      description="Pre-fills application portals with tailored proof under strict human-in-the-loop review."
      plannedFeatures={[
        "Playwright browser form pre-filling with verified candidate highlights",
        "LangGraph interrupt() approval gate: zero submissions without explicit user approval",
        "Tailored Markdown resume export citing audited GitHub repositories",
        "PostgreSQL application pipeline tracking (Applied, Screening, Interviewing, Offer)",
      ]}
    />
  );
}
