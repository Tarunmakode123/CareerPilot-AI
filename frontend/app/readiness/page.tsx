import { Award } from "lucide-react";
import { MilestonePlaceholder } from "@/components/ui/MilestonePlaceholder";

export default function ReadinessPage() {
  return (
    <MilestonePlaceholder
      moduleName="Evidence-Based Job Readiness Engine"
      milestone="Milestone 5"
      icon={Award}
      description="Certifies when you are objectively ready to apply with verified proof."
      plannedFeatures={[
        "Mathematical Readiness Index (0-100%) aggregating assessments, code proof, and mock interviews",
        "Target company threshold benchmarks (e.g. Tier-1 ready vs mid-market ready)",
        "Verified Candidate Evidence Dossier linking every skill to real GitHub repository code",
        "Clear pass/retry recommendations preventing premature application burns",
      ]}
    />
  );
}
