"use client";

import React, { useEffect, useState } from "react";
import { fetchCurrentProfile, updateProfile, addSkill } from "@/lib/api";
import { CandidateProfile } from "@/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { User, Mail, Briefcase, MapPin, Github, Plus, Check } from "lucide-react";

export default function ProfilePage() {
  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);

  // Form fields
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [currentTitle, setCurrentTitle] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("Junior (1-3y)");
  const [yearsExperience, setYearsExperience] = useState(2.0);
  const [location, setLocation] = useState("Remote");
  const [githubUsername, setGithubUsername] = useState("");
  const [bio, setBio] = useState("");

  // New Skill Modal/Input
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillCategory, setNewSkillCategory] = useState("Technical");
  const [newSkillProficiency, setNewSkillProficiency] = useState("Intermediate");

  useEffect(() => {
    async function load() {
      setLoading(true);
      const data = await fetchCurrentProfile();
      if (data) {
        setProfile(data);
        setFullName(data.full_name || "");
        setEmail(data.email || "");
        setCurrentTitle(data.current_title || "");
        setTargetRole(data.target_role || "");
        setExperienceLevel(data.experience_level || "Junior (1-3y)");
        setYearsExperience(data.years_of_experience || 0);
        setLocation(data.location || "Remote");
        setGithubUsername(data.github_username || "");
        setBio(data.bio || "");
      }
      setLoading(false);
    }
    load();
  }, []);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSaving(true);
    setSavedSuccess(false);

    const updated = await updateProfile(profile.id, {
      full_name: fullName,
      current_title: currentTitle,
      target_role: targetRole,
      experience_level: experienceLevel,
      years_of_experience: Number(yearsExperience),
      location,
      github_username: githubUsername,
      bio,
    });

    if (updated) {
      setProfile(updated);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
    }
    setSaving(false);
  };

  const handleAddSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile || !newSkillName.trim()) return;

    const added = await addSkill(profile.id, {
      name: newSkillName.trim(),
      category: newSkillCategory,
      proficiency: newSkillProficiency,
    });

    if (added) {
      setProfile({
        ...profile,
        skills: [...profile.skills, added],
      });
      setNewSkillName("");
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[50vh]">
        <div className="text-sm font-medium text-slate-500 animate-pulse">
          Loading Candidate Profile from Database...
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-12">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Candidate Career Profile</h2>
          <p className="text-xs text-slate-500">
            Define your current engineering background, experience tier, and target role for agent analysis.
          </p>
        </div>
        {savedSuccess && (
          <span className="flex items-center gap-1.5 text-xs font-semibold text-emerald-600 bg-emerald-50 px-3 py-1.5 rounded-lg border border-emerald-200">
            <Check className="w-3.5 h-3.5" /> Changes Saved to Database
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profile Edit Form */}
        <div className="lg:col-span-2">
          <Card className="border-slate-200/90 shadow-xs">
            <CardHeader>
              <CardTitle>Core Profile Information</CardTitle>
            </CardHeader>
            <CardContent className="p-6">
              <form onSubmit={handleSaveProfile} className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Full Legal Name</label>
                    <input
                      type="text"
                      className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      required
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Email Address</label>
                    <input
                      type="email"
                      className="w-full text-xs rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-slate-500 cursor-not-allowed"
                      value={email}
                      disabled
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Current Job Title</label>
                    <input
                      type="text"
                      className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                      value={currentTitle}
                      onChange={(e) => setCurrentTitle(e.target.value)}
                      placeholder="e.g. Software Engineer"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Target Career Role</label>
                    <input
                      type="text"
                      className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                      value={targetRole}
                      onChange={(e) => setTargetRole(e.target.value)}
                      placeholder="e.g. AI Systems Engineer"
                      required
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Experience Tier</label>
                    <select
                      className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                      value={experienceLevel}
                      onChange={(e) => setExperienceLevel(e.target.value)}
                    >
                      <option value="Fresher">Fresher (0-1y)</option>
                      <option value="Junior (1-3y)">Junior (1-3y)</option>
                      <option value="Mid-Level (3-5y)">Mid-Level (3-5y)</option>
                      <option value="Senior (5+y)">Senior (5+y)</option>
                      <option value="Lead / Staff">Lead / Staff</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Years of Experience</label>
                    <input
                      type="number"
                      step="0.5"
                      min="0"
                      className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                      value={yearsExperience}
                      onChange={(e) => setYearsExperience(Number(e.target.value))}
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Location Preference</label>
                    <input
                      type="text"
                      className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    GitHub Username (for Commit & Repository Auditing in M2)
                  </label>
                  <div className="relative">
                    <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-400 text-xs">@</span>
                    <input
                      type="text"
                      className="w-full text-xs rounded-lg border border-slate-300 pl-7 pr-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                      value={githubUsername}
                      onChange={(e) => setGithubUsername(e.target.value)}
                      placeholder="your-github-username"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Professional Bio</label>
                  <textarea
                    rows={3}
                    className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                    value={bio}
                    onChange={(e) => setBio(e.target.value)}
                  />
                </div>

                <div className="pt-2 flex justify-end">
                  <Button type="submit" isLoading={saving}>
                    Save Profile Changes
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>

        {/* Skills Management Panel */}
        <div className="space-y-6">
          <Card className="border-slate-200/90 shadow-xs">
            <CardHeader>
              <CardTitle>Add Technical Skill</CardTitle>
            </CardHeader>
            <CardContent className="p-6">
              <form onSubmit={handleAddSkill} className="space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Skill Name</label>
                  <input
                    type="text"
                    className="w-full text-xs rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500"
                    placeholder="e.g. LangGraph, Redis, Docker"
                    value={newSkillName}
                    onChange={(e) => setNewSkillName(e.target.value)}
                    required
                  />
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
                    <select
                      className="w-full text-xs rounded-lg border border-slate-300 px-2 py-2 text-slate-900 focus:outline-none"
                      value={newSkillCategory}
                      onChange={(e) => setNewSkillCategory(e.target.value)}
                    >
                      <option value="Language">Language</option>
                      <option value="Framework">Framework</option>
                      <option value="Database">Database</option>
                      <option value="Cloud/DevOps">Cloud/DevOps</option>
                      <option value="Architecture">Architecture</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Proficiency</label>
                    <select
                      className="w-full text-xs rounded-lg border border-slate-300 px-2 py-2 text-slate-900 focus:outline-none"
                      value={newSkillProficiency}
                      onChange={(e) => setNewSkillProficiency(e.target.value)}
                    >
                      <option value="Beginner">Beginner</option>
                      <option value="Intermediate">Intermediate</option>
                      <option value="Advanced">Advanced</option>
                      <option value="Expert">Expert</option>
                    </select>
                  </div>
                </div>

                <Button type="submit" variant="secondary" size="sm" className="w-full mt-2">
                  <Plus className="w-3.5 h-3.5 mr-1" /> Add Competency
                </Button>
              </form>
            </CardContent>
          </Card>

          {/* Current Skills Chips */}
          <Card className="border-slate-200/90 shadow-xs">
            <CardHeader>
              <CardTitle>Current Skills ({profile?.skills.length || 0})</CardTitle>
            </CardHeader>
            <CardContent className="p-4">
              <div className="flex flex-wrap gap-1.5">
                {profile?.skills.map((s) => (
                  <Badge key={s.id} variant="neutral" className="gap-1 py-1">
                    <span>{s.name}</span>
                    <span className="text-[10px] text-slate-400">({s.proficiency[0]})</span>
                  </Badge>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
