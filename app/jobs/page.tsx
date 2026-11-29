import { Briefcase } from "lucide-react";
import { MilestonePlaceholder } from "@/components/ui/MilestonePlaceholder";

export default function FindJobsPage() {
  return (
    <MilestonePlaceholder
      moduleName="Targeted Job Discovery"
      milestone="Milestone 6"
      icon={Briefcase}
      description="Discovers active openings matched to your verified readiness profile."
      plannedFeatures={[
        "Real-time portal aggregation across Greenhouse, Lever, and LinkedIn",
        "Deterministic ATS compatibility pre-score for every discovered opening",
        "Filtering by location, remote preference, and company engineering tier",
        "Direct export to tailored application queue",
      ]}
    />
  );
}
