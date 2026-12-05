"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";

import { ProjectRagWorkspace } from "@/components/project-rag-workspace";
import { getProject } from "@/lib/api";

export default function ProjectDetailPage() {
  const params = useParams<{ id: string }>();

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

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <Link href="/dashboard" className="text-xs text-zinc-400 hover:text-zinc-200">
          &larr; Workspaces &amp; Projects
        </Link>
        <h1 className="mt-2 text-2xl font-bold text-zinc-100">{project.name}</h1>
        {project.description && (
          <p className="mt-1 text-sm text-zinc-400">{project.description}</p>
        )}
      </div>

      <ProjectRagWorkspace projectId={project.id} initialTab="sources" />
    </div>
  );
}
