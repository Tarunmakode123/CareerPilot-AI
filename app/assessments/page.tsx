import { CheckSquare } from "lucide-react";
import { MilestonePlaceholder } from "@/components/ui/MilestonePlaceholder";

export default function AssessmentsPage() {
  return (
    <MilestonePlaceholder
      moduleName="Practical Technical Assessments"
      milestone="Milestone 3"
      icon={CheckSquare}
      description="Evaluates your practical coding abilities, architecture tradeoffs, and problem-solving."
      plannedFeatures={[
        "Targeted system design scenario evaluations with Google Gemini structured output",
        "Automated code review evaluating time complexity, error handling, and test coverage",
        "Objective competency ratings across Languages, Databases, and Distributed Systems",
        "Evidence persistence for your verified readiness dossier",
      ]}
    />
  );
}
