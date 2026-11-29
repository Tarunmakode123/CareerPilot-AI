import { Mic } from "lucide-react";
import { MilestonePlaceholder } from "@/components/ui/MilestonePlaceholder";

export default function InterviewsPage() {
  return (
    <MilestonePlaceholder
      moduleName="Technical Interview Simulation"
      milestone="Milestone 4"
      icon={Mic}
      description="Adaptive LangGraph stateful interviewer interrogating your technical decisions."
      plannedFeatures={[
        "Multi-round interview workflow (DSA, System Design, Behavioral/Experience)",
        "Deep probing on follow-ups (e.g. 'What happens if your primary node fails during replication?')",
        "Deterministic scoring of technical articulation, depth, and edge-case handling",
        "Granular rubric breakdown and actionable feedback after every session",
      ]}
    />
  );
}
