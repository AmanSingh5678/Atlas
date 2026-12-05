"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect } from "react";

import { ProjectRagWorkspace } from "@/components/project-rag-workspace";
import { listProjects } from "@/lib/api";
import { useAppStore } from "@/store/useAppStore";

export default function ChatPage() {
  const { activeProjectId, setActiveProjectId } = useAppStore();

  const { data: projects = [], isLoading } = useQuery({
    queryKey: ["projects-all"],
    queryFn: () => listProjects(),
  });

  useEffect(() => {
    if (!activeProjectId && projects.length > 0) {
      setActiveProjectId(projects[0].id);
    }
  }, [projects, activeProjectId, setActiveProjectId]);

  if (isLoading) {
    return <p className="text-sm text-zinc-400">Loading projects...</p>;
  }

  if (projects.length === 0) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <h1 className="text-2xl font-bold text-zinc-100">RAG Chat</h1>
        <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-6 text-sm text-zinc-400">
          Create a workspace and project first on the{" "}
          <Link href="/dashboard" className="text-indigo-400 hover:underline">
            Dashboard
          </Link>{" "}
          before uploading documents and chatting.
        </div>
      </div>
    );
  }

  const selectedProjectId = activeProjectId || projects[0].id;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-zinc-100">RAG Chat</h1>
          <p className="mt-1 text-sm text-zinc-400">
            Select a project to upload documents, run hybrid search, or chat with citations.
          </p>
        </div>

        <select
          value={selectedProjectId}
          onChange={(e) => setActiveProjectId(e.target.value)}
          className="rounded-lg border border-zinc-700 bg-zinc-950 px-3.5 py-2 text-sm text-zinc-100 outline-none focus:border-indigo-500"
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </div>

      <ProjectRagWorkspace projectId={selectedProjectId} initialTab="chat" />
    </div>
  );
}
