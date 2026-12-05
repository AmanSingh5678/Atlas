import Link from "next/link";
import { ArrowRight, Code2, Database, Sparkles } from "lucide-react";

export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-zinc-950 px-6 py-16 text-zinc-100">
      <div className="max-w-3xl text-center">
        <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-zinc-800 bg-zinc-900/70 px-3.5 py-1.5 text-xs font-medium text-indigo-300">
          <Sparkles className="h-3.5 w-3.5" />
          <span>Powered by Google Gemini &amp; Hybrid Vector + FTS Retrieval</span>
        </div>

        <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
          Atlas Code &amp; Knowledge Intelligence
        </h1>
        <p className="mt-5 text-base leading-relaxed text-zinc-400 sm:text-lg">
          Upload project documentation, connect repositories, and get cited,
          context-aware answers backed by multi-tenant RBAC, pgvector hybrid
          search, and an inspectable tool-calling agent.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Link
            href="/register"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-500"
          >
            Get Started
            <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            href="/login"
            className="inline-flex items-center gap-2 rounded-lg border border-zinc-700 bg-zinc-900 px-5 py-2.5 text-sm font-semibold text-zinc-200 transition hover:bg-zinc-800"
          >
            Sign In
          </Link>
        </div>

        <div className="mt-14 grid gap-4 text-left sm:grid-cols-3">
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5">
            <Database className="mb-3 h-5 w-5 text-indigo-400" />
            <h2 className="font-semibold text-zinc-100">Multi-Tenant RBAC</h2>
            <p className="mt-1 text-sm text-zinc-400">
              Organizations, workspaces, and projects isolated by role-based
              access control.
            </p>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5">
            <Sparkles className="mb-3 h-5 w-5 text-indigo-400" />
            <h2 className="font-semibold text-zinc-100">Hybrid RAG</h2>
            <p className="mt-1 text-sm text-zinc-400">
              Vector search + BM25 full-text fused with Reciprocal Rank Fusion
              and line citations.
            </p>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5">
            <Code2 className="mb-3 h-5 w-5 text-indigo-400" />
            <h2 className="font-semibold text-zinc-100">Code Intelligence</h2>
            <p className="mt-1 text-sm text-zinc-400">
              AST-aware symbol indexing, call-graph traversal, and multi-step
              agent reasoning.
            </p>
          </div>
        </div>
      </div>
    </main>
  );
}
