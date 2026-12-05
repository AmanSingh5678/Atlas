"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, FolderPlus, Layers, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";

import {
  createOrganization,
  createProject,
  createWorkspace,
  deleteProject,
  listOrganizations,
  listProjects,
  listWorkspaces,
} from "@/lib/api";
import { useAppStore } from "@/store/useAppStore";

export default function DashboardPage() {
  const queryClient = useQueryClient();
  const {
    activeOrganizationId,
    activeWorkspaceId,
    setActiveOrganizationId,
    setActiveWorkspaceId,
  } = useAppStore();

  const [newOrgName, setNewOrgName] = useState("");
  const [newWsName, setNewWsName] = useState("");
  const [newWsDesc, setNewWsDesc] = useState("");
  const [newProjName, setNewProjName] = useState("");
  const [newProjDesc, setNewProjDesc] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  const { data: orgs = [] } = useQuery({
    queryKey: ["organizations"],
    queryFn: listOrganizations,
  });

  useEffect(() => {
    if (!activeOrganizationId && orgs.length > 0) {
      setActiveOrganizationId(orgs[0].id);
    }
  }, [orgs, activeOrganizationId, setActiveOrganizationId]);

  const { data: workspaces = [] } = useQuery({
    queryKey: ["workspaces", activeOrganizationId],
    queryFn: () => listWorkspaces(activeOrganizationId || undefined),
    enabled: Boolean(activeOrganizationId),
  });

  useEffect(() => {
    if (!activeWorkspaceId && workspaces.length > 0) {
      setActiveWorkspaceId(workspaces[0].id);
    }
  }, [workspaces, activeWorkspaceId, setActiveWorkspaceId]);

  const { data: projects = [] } = useQuery({
    queryKey: ["projects", activeWorkspaceId],
    queryFn: () => listProjects(activeWorkspaceId || undefined),
    enabled: Boolean(activeWorkspaceId),
  });

  const createOrgMutation = useMutation({
    mutationFn: createOrganization,
    onSuccess: (org) => {
      queryClient.invalidateQueries({ queryKey: ["organizations"] });
      setActiveOrganizationId(org.id);
      setNewOrgName("");
      setFeedback(`Organization "${org.name}" created.`);
    },
  });

  const createWsMutation = useMutation({
    mutationFn: createWorkspace,
    onSuccess: (ws) => {
      queryClient.invalidateQueries({ queryKey: ["workspaces", activeOrganizationId] });
      setActiveWorkspaceId(ws.id);
      setNewWsName("");
      setNewWsDesc("");
      setFeedback(`Workspace "${ws.name}" created.`);
    },
  });

  const createProjMutation = useMutation({
    mutationFn: createProject,
    onSuccess: (proj) => {
      queryClient.invalidateQueries({ queryKey: ["projects", activeWorkspaceId] });
      setNewProjName("");
      setNewProjDesc("");
      setFeedback(`Project "${proj.name}" created.`);
    },
  });

  const deleteProjMutation = useMutation({
    mutationFn: deleteProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects", activeWorkspaceId] });
    },
  });

  function handleCreateOrg(e: FormEvent) {
    e.preventDefault();
    if (!newOrgName.trim()) return;
    createOrgMutation.mutate({ name: newOrgName.trim() });
  }

  function handleCreateWs(e: FormEvent) {
    e.preventDefault();
    if (!activeOrganizationId || !newWsName.trim()) return;
    createWsMutation.mutate({
      organization_id: activeOrganizationId,
      name: newWsName.trim(),
      description: newWsDesc.trim() || undefined,
    });
  }

  function handleCreateProj(e: FormEvent) {
    e.preventDefault();
    if (!activeWorkspaceId || !newProjName.trim()) return;
    createProjMutation.mutate({
      workspace_id: activeWorkspaceId,
      name: newProjName.trim(),
      description: newProjDesc.trim() || undefined,
    });
  }

  return (
    <div className="mx-auto max-w-6xl space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-zinc-100">Developer Workspaces</h1>
        <p className="mt-1 text-sm text-zinc-400">
          Manage your Organizations, Workspaces, and Projects (Phase 0 Foundation).
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-indigo-800/60 bg-indigo-950/40 px-4 py-2.5 text-sm text-indigo-200">
          {feedback}
        </div>
      )}

      {/* Organization selector & creation */}
      <section className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5">
        <div className="mb-4 flex items-center gap-2">
          <Building2 className="h-4 w-4 text-indigo-400" />
          <h2 className="font-semibold text-zinc-100">Organizations</h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {orgs.map((org) => (
            <button
              key={org.id}
              onClick={() => setActiveOrganizationId(org.id)}
              className={`rounded-lg border px-3 py-1.5 text-sm font-medium transition ${
                org.id === activeOrganizationId
                  ? "border-indigo-500 bg-indigo-600/20 text-indigo-200"
                  : "border-zinc-700 bg-zinc-950 text-zinc-300 hover:border-zinc-600"
              }`}
            >
              {org.name}
              {org.role ? (
                <span className="ml-2 text-xs text-zinc-400">({org.role})</span>
              ) : null}
            </button>
          ))}
        </div>

        <form onSubmit={handleCreateOrg} className="mt-4 flex flex-wrap gap-2">
          <input
            type="text"
            value={newOrgName}
            onChange={(e) => setNewOrgName(e.target.value)}
            placeholder="New organization name..."
            className="w-64 rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-1.5 text-sm text-zinc-100 outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={createOrgMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-zinc-800 px-3 py-1.5 text-sm font-medium text-zinc-100 hover:bg-zinc-700"
          >
            <Plus className="h-4 w-4" />
            Add Org
          </button>
        </form>
      </section>

      {/* Workspaces */}
      <section className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5">
        <div className="mb-4 flex items-center gap-2">
          <Layers className="h-4 w-4 text-indigo-400" />
          <h2 className="font-semibold text-zinc-100">Workspaces</h2>
        </div>

        <div className="flex flex-wrap gap-2">
          {workspaces.length === 0 ? (
            <p className="text-sm text-zinc-500">No workspaces yet. Create one below.</p>
          ) : (
            workspaces.map((ws) => (
              <button
                key={ws.id}
                onClick={() => setActiveWorkspaceId(ws.id)}
                className={`rounded-lg border px-3 py-1.5 text-sm font-medium transition ${
                  ws.id === activeWorkspaceId
                    ? "border-indigo-500 bg-indigo-600/20 text-indigo-200"
                    : "border-zinc-700 bg-zinc-950 text-zinc-300 hover:border-zinc-600"
                }`}
              >
                {ws.name}
              </button>
            ))
          )}
        </div>

        <form onSubmit={handleCreateWs} className="mt-4 flex flex-wrap gap-2">
          <input
            type="text"
            value={newWsName}
            onChange={(e) => setNewWsName(e.target.value)}
            placeholder="New workspace name..."
            className="w-56 rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-1.5 text-sm text-zinc-100 outline-none focus:border-indigo-500"
          />
          <input
            type="text"
            value={newWsDesc}
            onChange={(e) => setNewWsDesc(e.target.value)}
            placeholder="Description (optional)"
            className="w-64 rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-1.5 text-sm text-zinc-100 outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={!activeOrganizationId || createWsMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-zinc-800 px-3 py-1.5 text-sm font-medium text-zinc-100 hover:bg-zinc-700 disabled:opacity-50"
          >
            <Plus className="h-4 w-4" />
            Add Workspace
          </button>
        </form>
      </section>

      {/* Projects */}
      <section className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5">
        <div className="mb-4 flex items-center gap-2">
          <FolderPlus className="h-4 w-4 text-indigo-400" />
          <h2 className="font-semibold text-zinc-100">Projects</h2>
        </div>

        {!activeWorkspaceId ? (
          <p className="text-sm text-zinc-500">Select or create a workspace first.</p>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {projects.map((project) => (
                <div
                  key={project.id}
                  className="flex flex-col justify-between rounded-xl border border-zinc-800 bg-zinc-950 p-4"
                >
                  <div>
                    <Link
                      href={`/projects/${project.id}`}
                      className="text-base font-semibold text-zinc-100 hover:text-indigo-400"
                    >
                      {project.name}
                    </Link>
                    <p className="mt-1 text-xs text-zinc-500">{project.slug}</p>
                    {project.description && (
                      <p className="mt-2 text-sm text-zinc-400">{project.description}</p>
                    )}
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-zinc-800/80 pt-3">
                    <Link
                      href={`/projects/${project.id}`}
                      className="text-xs font-medium text-indigo-400 hover:underline"
                    >
                      Open project &rarr;
                    </Link>
                    <button
                      onClick={() => deleteProjMutation.mutate(project.id)}
                      title="Delete project"
                      className="text-zinc-500 transition hover:text-red-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleCreateProj} className="mt-5 flex flex-wrap gap-2">
              <input
                type="text"
                value={newProjName}
                onChange={(e) => setNewProjName(e.target.value)}
                placeholder="New project name..."
                className="w-56 rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-1.5 text-sm text-zinc-100 outline-none focus:border-indigo-500"
              />
              <input
                type="text"
                value={newProjDesc}
                onChange={(e) => setNewProjDesc(e.target.value)}
                placeholder="Description (optional)"
                className="w-64 rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-1.5 text-sm text-zinc-100 outline-none focus:border-indigo-500"
              />
              <button
                type="submit"
                disabled={createProjMutation.isPending}
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                <Plus className="h-4 w-4" />
                Create Project
              </button>
            </form>
          </>
        )}
      </section>
    </div>
  );
}
