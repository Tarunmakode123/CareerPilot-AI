import { GitCompare } from "lucide-react";
import { MilestonePlaceholder } from "@/components/ui/MilestonePlaceholder";

export default function SkillGapPage() {
  return (
    <MilestonePlaceholder
      moduleName="Skill Gap Analysis Engine"
      milestone="Milestone 2"
      icon={GitCompare}
      description="Compares your verified GitHub code and profile against real-time market requirements."
      plannedFeatures={[
        "Playwright headless Chromium crawler scraping live Greenhouse/Lever postings",
        "GitHub API & MCP commit auditor verifying real code proof",
        "Deterministic mathematical skill gap delta score (0-100%)",
        "Identification of missing core competencies vs stretch keywords",
      ]}
    />
  );
}
