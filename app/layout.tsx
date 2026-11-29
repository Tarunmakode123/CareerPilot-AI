import type { Metadata } from "next";
import "@/app/globals.css";
import { Sidebar } from "@/components/navigation/Sidebar";
import { Header } from "@/components/navigation/Header";

export const metadata: Metadata = {
  title: "CareerPilot AI | Autonomous Career Preparation & Job Application Agent",
  description:
    "End-to-end autonomous AI career agent: skill gap analysis, personalized roadmaps, code audits, mock interviews, and tailored job applications.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="flex h-screen overflow-hidden bg-slate-50 text-slate-900">
        {/* Responsive Desktop Sidebar */}
        <Sidebar />

        {/* Main Content Area */}
        <div className="flex-1 flex flex-col h-screen overflow-hidden">
          <Header />
          <main className="flex-1 overflow-y-auto p-8 space-y-6">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
