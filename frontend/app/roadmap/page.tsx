import { Map } from "lucide-react";
import { MilestonePlaceholder } from "@/components/ui/MilestonePlaceholder";

export default function RoadmapPage() {
  return (
    <MilestonePlaceholder
      moduleName="Personalized Preparation Roadmap"
      milestone="Milestone 3"
      icon={Map}
      description="Adaptive timeline and project-driven learning plan tailored to your exact experience level."
      plannedFeatures={[
        "Week-by-week prioritized learning sprints targeting missing market skills",
        "Curated engineering reference architectures and RFC reading material",
        "Hands-on project specifications closing identified architecture gaps",
        "Progress tracking saved in PostgreSQL database",
      ]}
    />
  );
}
