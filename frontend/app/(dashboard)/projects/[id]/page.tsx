"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";

import { getProject } from "@/lib/api";

type TabKey = "sources" | "search" | "chat" | "analytics";

export default function ProjectDetailPage() {
  const params = useParams<{ id: string }>();
  const [activeTab, setActiveTab] = useState<TabKey>("sources");

  const { data: project, isLoading } = useQuery({
    queryKey: ["project", params.id],
    queryFn: () => getProject(params.id),
  });

  if (isLoading) {
    return <p className="text-sm text-zinc-400">Loading project...</p>;
  }

  if (!project) {
    return (
      <div className="space-y-2">
        <p className="text-sm text-red-400">Project not found.</p>
        <Link href="/dashboard" className="text-sm text-indigo-400 hover:underline">
          &larr; Back to Dashboard
        </Link>
      </div>
    );
  }

  const tabs: { key: TabKey; label: string; phase: string }[] = [
    { key: "sources", label: "Sources", phase: "Phase 1" },
    { key: "search", label: "Hybrid Search", phase: "Phase 1" },
    { key: "chat", label: "RAG Chat", phase: "Phase 1" },
    { key: "analytics", label: "Analytics", phase: "Phase 4" },
  ];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <Link href="/dashboard" className="text-xs text-zinc-400 hover:text-zinc-200">
          &larr; Workspaces &amp; Projects
        </Link>
        <h1 className="mt-2 text-2xl font-bold text-zinc-100">{project.name}</h1>
        {project.description && (
          <p className="mt-1 text-sm text-zinc-400">{project.description}</p>
        )}
      </div>

      <div className="flex gap-2 border-b border-zinc-800 pb-2">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`rounded-lg px-3.5 py-1.5 text-sm font-medium transition ${
              activeTab === tab.key
                ? "bg-indigo-600/20 text-indigo-300"
                : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200"
            }`}
          >
            {tab.label}
            <span className="ml-1.5 text-xs text-zinc-500">({tab.phase})</span>
          </button>
        ))}
      </div>

      <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-6 text-sm text-zinc-400">
        {activeTab === "sources" && (
          <p>
            Document upload (PDF, Markdown, TXT, HTML, DOCX, Excel) and GitHub
            repository connection will be wired here in Phases 1 &amp; 2.
          </p>
        )}
        {activeTab === "search" && (
          <p>Hybrid vector + full-text RRF search UI will be wired here in Phase 1.</p>
        )}
        {activeTab === "chat" && (
          <p>Streaming Gemini RAG chat with line citations will be wired here in Phase 1.</p>
        )}
        {activeTab === "analytics" && (
          <p>Project usage, latency, and top query metrics will be wired here in Phase 4.</p>
        )}
      </div>
    </div>
  );
}
