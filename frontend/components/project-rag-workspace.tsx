"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  FileText,
  Loader2,
  MessageSquare,
  Plus,
  RefreshCw,
  Search,
  Send,
  Trash2,
  Upload,
} from "lucide-react";
import { FormEvent, useEffect, useState } from "react";

import {
  ChatCitation,
  ChatMessage,
  deleteChatSession,
  deleteSource,
  hybridSearch,
  listChatSessions,
  listSessionMessages,
  listSources,
  reprocessSource,
  SearchHit,
  SourceItem,
  streamChat,
  uploadDocument,
} from "@/lib/api";

export type RagTabKey = "sources" | "search" | "chat";

function formatLocation(loc: {
  page_number?: number | null;
  start_line?: number | null;
  end_line?: number | null;
}): string {
  const parts: string[] = [];
  if (loc.page_number != null) parts.push(`p.${loc.page_number}`);
  if (loc.start_line != null && loc.end_line != null) {
    parts.push(`L${loc.start_line}-${loc.end_line}`);
  }
  return parts.join(" · ");
}

function StatusBadge({ status }: { status: SourceItem["status"] }) {
  const styles: Record<SourceItem["status"], string> = {
    pending: "border-amber-700/60 bg-amber-950/50 text-amber-300",
    processing: "border-indigo-700/60 bg-indigo-950/50 text-indigo-300",
    ready: "border-emerald-700/60 bg-emerald-950/50 text-emerald-300",
    failed: "border-red-700/60 bg-red-950/50 text-red-300",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${styles[status]}`}
    >
      {(status === "pending" || status === "processing") && (
        <Loader2 className="h-3 w-3 animate-spin" />
      )}
      {status}
    </span>
  );
}

export function ProjectRagWorkspace({
  projectId,
  initialTab = "sources",
}: {
  projectId: string;
  initialTab?: RagTabKey;
}) {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<RagTabKey>(initialTab);

  // Upload state
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [topK, setTopK] = useState(8);
  const [searchResults, setSearchResults] = useState<SearchHit[]>([]);
  const [searchError, setSearchError] = useState<string | null>(null);

  // Chat state
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [chatInput, setChatInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingAnswer, setStreamingAnswer] = useState("");
  const [streamingCitations, setStreamingCitations] = useState<ChatCitation[]>([]);
  const [pendingUserPrompt, setPendingUserPrompt] = useState<string | null>(null);
  const [chatError, setChatError] = useState<string | null>(null);
  const [expandedCitation, setExpandedCitation] = useState<string | null>(null);

  // Sources query (polls every 2.5s while any source is pending/processing)
  const { data: sources = [], isLoading: sourcesLoading } = useQuery({
    queryKey: ["sources", projectId],
    queryFn: () => listSources(projectId),
    refetchInterval: (query) => {
      const items = query.state.data;
      if (!items) return false;
      return items.some((s) => s.status === "pending" || s.status === "processing")
        ? 2500
        : false;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => uploadDocument(projectId, file),
    onSuccess: () => {
      setUploadError(null);
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
    },
    onError: (err: unknown) => {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail || "Upload failed.";
      setUploadError(detail);
    },
  });

  const reprocessMutation = useMutation({
    mutationFn: reprocessSource,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
    },
  });

  const deleteSourceMutation = useMutation({
    mutationFn: deleteSource,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["sources", projectId] });
    },
  });

  const searchMutation = useMutation({
    mutationFn: () => hybridSearch(projectId, searchQuery, topK),
    onSuccess: (data) => {
      setSearchError(null);
      setSearchResults(data.results);
    },
    onError: (err: unknown) => {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail || "Search failed.";
      setSearchError(detail);
    },
  });

  const { data: sessions = [] } = useQuery({
    queryKey: ["chat-sessions", projectId],
    queryFn: () => listChatSessions(projectId),
  });

  const { data: sessionMessages = [] } = useQuery({
    queryKey: ["chat-messages", activeSessionId],
    queryFn: () => listSessionMessages(activeSessionId!),
    enabled: Boolean(activeSessionId),
  });

  useEffect(() => {
    setActiveSessionId(null);
    setSearchResults([]);
  }, [projectId]);

  const deleteSessionMutation = useMutation({
    mutationFn: deleteChatSession,
    onSuccess: (_, deletedId) => {
      if (activeSessionId === deletedId) {
        setActiveSessionId(null);
      }
      queryClient.invalidateQueries({ queryKey: ["chat-sessions", projectId] });
    },
  });

  function handleFileChange(files: FileList | null) {
    if (!files || files.length === 0) return;
    Array.from(files).forEach((file) => uploadMutation.mutate(file));
  }

  function handleSearchSubmit(e: FormEvent) {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    searchMutation.mutate();
  }

  async function handleChatSubmit(e: FormEvent) {
    e.preventDefault();
    const prompt = chatInput.trim();
    if (!prompt || isStreaming) return;

    setChatInput("");
    setChatError(null);
    setPendingUserPrompt(prompt);
    setStreamingAnswer("");
    setStreamingCitations([]);
    setIsStreaming(true);

    let resolvedSessionId = activeSessionId;

    try {
      await streamChat(
        {
          project_id: projectId,
          session_id: activeSessionId,
          query: prompt,
        },
        {
          onSession: (s) => {
            resolvedSessionId = s.session_id;
            setActiveSessionId(s.session_id);
          },
          onCitations: (citations) => {
            setStreamingCitations(citations);
          },
          onToken: (text) => {
            setStreamingAnswer((prev) => prev + text);
          },
          onDone: async () => {
            setPendingUserPrompt(null);
            setStreamingAnswer("");
            setStreamingCitations([]);
            await queryClient.invalidateQueries({
              queryKey: ["chat-sessions", projectId],
            });
            if (resolvedSessionId) {
              await queryClient.invalidateQueries({
                queryKey: ["chat-messages", resolvedSessionId],
              });
            }
          },
          onError: (detail) => {
            setChatError(detail);
          },
        }
      );
    } catch (err: unknown) {
      setChatError(err instanceof Error ? err.message : "Failed to stream answer.");
    } finally {
      setIsStreaming(false);
    }
  }

  const tabs: { key: RagTabKey; label: string; icon: typeof FileText }[] = [
    { key: "sources", label: `Sources (${sources.length})`, icon: FileText },
    { key: "search", label: "Hybrid Search", icon: Search },
    { key: "chat", label: "RAG Chat", icon: MessageSquare },
  ];

  const displayedMessages: ChatMessage[] = activeSessionId ? sessionMessages : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-2 border-b border-zinc-800 pb-3">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
                active
                  ? "bg-indigo-600/20 text-indigo-300"
                  : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200"
              }`}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* SOURCES TAB */}
      {activeTab === "sources" && (
        <div className="space-y-6">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-zinc-700 bg-zinc-900/40 px-6 py-10 text-center transition hover:border-indigo-500 hover:bg-zinc-900/70">
            <Upload className="mb-3 h-8 w-8 text-indigo-400" />
            <p className="text-sm font-medium text-zinc-200">
              {uploadMutation.isPending
                ? "Uploading to MinIO & queueing Celery ingestion..."
                : "Click to upload project documents"}
            </p>
            <p className="mt-1 text-xs text-zinc-500">
              Supports PDF, Markdown (.md), TXT, HTML, DOCX, XLSX, CSV, JSON, YAML
            </p>
            <input
              type="file"
              multiple
              accept=".pdf,.md,.markdown,.txt,.html,.htm,.docx,.doc,.xlsx,.xlsm,.csv,.json,.yaml,.yml,.rst,.log"
              className="hidden"
              onChange={(e) => {
                handleFileChange(e.target.files);
                e.target.value = "";
              }}
            />
          </label>

          {uploadError && (
            <div className="rounded-lg border border-red-800/60 bg-red-950/50 px-4 py-2.5 text-sm text-red-300">
              {uploadError}
            </div>
          )}

          <div className="rounded-xl border border-zinc-800 bg-zinc-900/40">
            <div className="border-b border-zinc-800 px-5 py-3.5">
              <h2 className="text-sm font-semibold text-zinc-200">Indexed Sources</h2>
            </div>

            {sourcesLoading ? (
              <p className="p-5 text-sm text-zinc-500">Loading sources...</p>
            ) : sources.length === 0 ? (
              <p className="p-5 text-sm text-zinc-500">
                No documents uploaded yet. Upload a file above to start indexing.
              </p>
            ) : (
              <ul className="divide-y divide-zinc-800/80">
                {sources.map((src) => (
                  <li
                    key={src.id}
                    className="flex flex-wrap items-center justify-between gap-4 px-5 py-4"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-3">
                        <span className="truncate font-medium text-zinc-100">
                          {src.name}
                        </span>
                        <StatusBadge status={src.status} />
                      </div>
                      <p className="mt-1 text-xs text-zinc-500">
                        {src.chunk_count} chunks ·{" "}
                        {src.documents[0]
                          ? `${(src.documents[0].file_size / 1024).toFixed(1)} KB`
                          : "—"}
                      </p>
                      {src.error_message && (
                        <p className="mt-1.5 text-xs text-red-400">
                          Error: {src.error_message}
                        </p>
                      )}
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => reprocessMutation.mutate(src.id)}
                        title="Reprocess document"
                        className="rounded-lg border border-zinc-700 p-2 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
                      >
                        <RefreshCw className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => deleteSourceMutation.mutate(src.id)}
                        title="Delete source"
                        className="rounded-lg border border-zinc-700 p-2 text-zinc-400 hover:border-red-800 hover:bg-red-950/40 hover:text-red-300"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      {/* HYBRID SEARCH TAB */}
      {activeTab === "search" && (
        <div className="space-y-5">
          <form onSubmit={handleSearchSubmit} className="flex flex-wrap gap-2">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search uploaded docs (hybrid pgvector + BM25 RRF)..."
              className="flex-1 rounded-lg border border-zinc-700 bg-zinc-950 px-4 py-2 text-sm text-zinc-100 outline-none focus:border-indigo-500"
            />
            <select
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value))}
              className="rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm text-zinc-200 outline-none"
            >
              <option value={5}>Top 5</option>
              <option value={8}>Top 8</option>
              <option value={12}>Top 12</option>
            </select>
            <button
              type="submit"
              disabled={searchMutation.isPending}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              <Search className="h-4 w-4" />
              {searchMutation.isPending ? "Searching..." : "Search"}
            </button>
          </form>

          {searchError && (
            <div className="rounded-lg border border-red-800/60 bg-red-950/50 px-4 py-2.5 text-sm text-red-300">
              {searchError}
            </div>
          )}

          <div className="space-y-3">
            {searchResults.length === 0 ? (
              <p className="text-sm text-zinc-500">
                Enter a query above to run hybrid vector + full-text retrieval.
              </p>
            ) : (
              searchResults.map((hit, idx) => (
                <div
                  key={hit.chunk_id}
                  className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-4"
                >
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-indigo-600/20 px-2 py-0.5 text-xs font-semibold text-indigo-300">
                        #{idx + 1}
                      </span>
                      <span className="text-sm font-medium text-zinc-100">
                        {hit.filename}
                      </span>
                      {formatLocation(hit) && (
                        <span className="text-xs text-zinc-500">
                          {formatLocation(hit)}
                        </span>
                      )}
                    </div>
                    <span className="text-xs text-zinc-400">
                      RRF score: {hit.score.toFixed(4)}
                    </span>
                  </div>
                  <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-zinc-300">
                    {hit.content}
                  </pre>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* RAG CHAT TAB */}
      {activeTab === "chat" && (
        <div className="grid gap-6 lg:grid-cols-[240px_1fr]">
          {/* Sessions sidebar */}
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-3">
            <button
              onClick={() => setActiveSessionId(null)}
              className="mb-3 flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
            >
              <Plus className="h-3.5 w-3.5" />
              New Chat
            </button>

            <div className="space-y-1">
              {sessions.length === 0 ? (
                <p className="px-2 py-3 text-xs text-zinc-500">No chat history yet.</p>
              ) : (
                sessions.map((s) => (
                  <div
                    key={s.id}
                    className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs ${
                      activeSessionId === s.id
                        ? "bg-zinc-800 text-zinc-100"
                        : "text-zinc-400 hover:bg-zinc-800/50 hover:text-zinc-200"
                    }`}
                  >
                    <button
                      onClick={() => setActiveSessionId(s.id)}
                      className="flex-1 truncate text-left"
                    >
                      {s.title}
                    </button>
                    <button
                      onClick={() => deleteSessionMutation.mutate(s.id)}
                      className="ml-1 opacity-0 group-hover:opacity-100 hover:text-red-400"
                      title="Delete session"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Conversation thread */}
          <div className="flex min-h-[520px] flex-col rounded-xl border border-zinc-800 bg-zinc-900/40">
            <div className="flex-1 space-y-5 overflow-y-auto p-5">
              {displayedMessages.length === 0 && !pendingUserPrompt ? (
                <div className="flex h-full flex-col items-center justify-center py-16 text-center">
                  <MessageSquare className="mb-3 h-8 w-8 text-indigo-400" />
                  <p className="text-sm font-medium text-zinc-200">
                    Ask a question about your uploaded documents
                  </p>
                  <p className="mt-1 max-w-md text-xs text-zinc-500">
                    Atlas retrieves relevant chunks with hybrid search and streams
                    cited answers from Google Gemini.
                  </p>
                </div>
              ) : (
                <>
                  {displayedMessages.map((msg) => (
                    <div
                      key={msg.id}
                      className={`flex flex-col ${
                        msg.role === "user" ? "items-end" : "items-start"
                      }`}
                    >
                      <div
                        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                          msg.role === "user"
                            ? "bg-indigo-600 text-white"
                            : "border border-zinc-800 bg-zinc-950 text-zinc-200"
                        }`}
                      >
                        <div className="whitespace-pre-wrap">{msg.content}</div>

                        {msg.role === "assistant" && msg.citations.length > 0 && (
                          <div className="mt-3 border-t border-zinc-800 pt-2.5">
                            <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
                              Citations
                            </p>
                            <div className="flex flex-wrap gap-1.5">
                              {msg.citations.map((cit, idx) => {
                                const key = `${msg.id}-${cit.chunk_id}`;
                                const isOpen = expandedCitation === key;
                                return (
                                  <button
                                    key={key}
                                    type="button"
                                    onClick={() =>
                                      setExpandedCitation(isOpen ? null : key)
                                    }
                                    className="rounded-md border border-zinc-700 bg-zinc-900 px-2 py-0.5 text-xs text-indigo-300 hover:border-indigo-500"
                                  >
                                    [{idx + 1}] {cit.filename || "source"}{" "}
                                    {formatLocation(cit) ? `· ${formatLocation(cit)}` : ""}
                                  </button>
                                );
                              })}
                            </div>
                            {msg.citations.map((cit) => {
                              const key = `${msg.id}-${cit.chunk_id}`;
                              if (expandedCitation !== key || !cit.excerpt) return null;
                              return (
                                <div
                                  key={`${key}-excerpt`}
                                  className="mt-2 rounded-lg border border-zinc-800 bg-zinc-900/70 p-2.5 text-xs text-zinc-300"
                                >
                                  {cit.excerpt}
                                  {cit.excerpt.length >= 260 ? "..." : ""}
                                </div>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}

                  {pendingUserPrompt && (
                    <>
                      <div className="flex justify-end">
                        <div className="max-w-[85%] rounded-2xl bg-indigo-600 px-4 py-3 text-sm text-white">
                          {pendingUserPrompt}
                        </div>
                      </div>
                      <div className="flex justify-start">
                        <div className="max-w-[85%] rounded-2xl border border-zinc-800 bg-zinc-950 px-4 py-3 text-sm text-zinc-200">
                          <div className="whitespace-pre-wrap">
                            {streamingAnswer || (
                              <span className="inline-flex items-center gap-2 text-zinc-400">
                                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                                Retrieving context &amp; streaming Gemini response...
                              </span>
                            )}
                          </div>
                          {streamingCitations.length > 0 && (
                            <div className="mt-3 flex flex-wrap gap-1.5 border-t border-zinc-800 pt-2.5">
                              {streamingCitations.map((cit, idx) => (
                                <span
                                  key={cit.chunk_id}
                                  className="rounded-md border border-zinc-700 bg-zinc-900 px-2 py-0.5 text-xs text-indigo-300"
                                >
                                  [{cit.index || idx + 1}] {cit.filename || "source"}{" "}
                                  {formatLocation(cit) ? `· ${formatLocation(cit)}` : ""}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    </>
                  )}
                </>
              )}
            </div>

            {chatError && (
              <div className="mx-5 mb-3 rounded-lg border border-red-800/60 bg-red-950/50 px-3 py-2 text-xs text-red-300">
                {chatError}
              </div>
            )}

            <form
              onSubmit={handleChatSubmit}
              className="flex gap-2 border-t border-zinc-800 p-4"
            >
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Ask a question about this project's documents..."
                className="flex-1 rounded-lg border border-zinc-700 bg-zinc-950 px-4 py-2 text-sm text-zinc-100 outline-none focus:border-indigo-500"
              />
              <button
                type="submit"
                disabled={isStreaming || !chatInput.trim()}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                Send
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
