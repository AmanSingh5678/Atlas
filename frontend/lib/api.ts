import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import { clearTokens, getAccessToken, getRefreshToken, setTokens } from "./auth";

export type Role = "owner" | "admin" | "member" | "viewer";

export interface Organization {
  id: string;
  name: string;
  slug: string;
  role?: Role;
  created_at: string;
  updated_at: string;
}

export interface Workspace {
  id: string;
  organization_id: string;
  name: string;
  slug: string;
  description?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: string;
  workspace_id: string;
  name: string;
  slug: string;
  description?: string | null;
  created_at: string;
  updated_at: string;
}

export interface UserMe {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  github_username?: string | null;
  memberships: {
    organization_id: string;
    organization_name: string;
    organization_slug: string;
    role: Role;
  }[];
}

export type IndexStatus = "pending" | "processing" | "ready" | "failed";

export interface DocumentItem {
  id: string;
  source_id: string;
  filename: string;
  mime_type: string;
  file_size: number;
  storage_key?: string | null;
  created_at: string;
}

export interface SourceItem {
  id: string;
  project_id: string;
  name: string;
  source_type: "document" | "github_repo";
  status: IndexStatus;
  error_message?: string | null;
  created_at: string;
  documents: DocumentItem[];
  chunk_count: number;
}

export interface SearchHit {
  chunk_id: string;
  document_id: string;
  source_id: string;
  filename: string;
  content: string;
  score: number;
  start_line?: number | null;
  end_line?: number | null;
  page_number?: number | null;
}

export interface ChatSession {
  id: string;
  project_id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatCitation {
  id?: string;
  index?: number;
  chunk_id: string;
  relevance_score: number;
  filename?: string | null;
  start_line?: number | null;
  end_line?: number | null;
  page_number?: number | null;
  excerpt?: string | null;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  token_count: number;
  latency_ms?: number | null;
  created_at: string;
  citations: ChatCitation[];
}

export const api = axios.create({
  baseURL: "/api/v1",
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    clearTokens();
    return null;
  }
  try {
    const res = await axios.post("/api/v1/auth/refresh", {
      refresh_token: refreshToken,
    });
    setTokens(res.data);
    return res.data.access_token;
  } catch {
    clearTokens();
    return null;
  }
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined;

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes("/auth/login") &&
      !originalRequest.url?.includes("/auth/register") &&
      !originalRequest.url?.includes("/auth/refresh")
    ) {
      originalRequest._retry = true;
      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null;
        });
      }
      const newToken = await refreshPromise;
      if (newToken) {
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return api(originalRequest);
      }
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export async function registerUser(payload: {
  email: string;
  password: string;
  full_name: string;
  organization_name?: string;
}) {
  const res = await api.post("/auth/register", payload);
  setTokens(res.data.tokens);
  return res.data;
}

export async function loginUser(payload: { email: string; password: string }) {
  const res = await api.post("/auth/login", payload);
  setTokens(res.data);
  return res.data;
}

export async function getMe(): Promise<UserMe> {
  const res = await api.get<UserMe>("/users/me");
  return res.data;
}

export async function listOrganizations(): Promise<Organization[]> {
  const res = await api.get<Organization[]>("/organizations");
  return res.data;
}

export async function createOrganization(payload: {
  name: string;
}): Promise<Organization> {
  const res = await api.post<Organization>("/organizations", payload);
  return res.data;
}

export async function listWorkspaces(organizationId?: string): Promise<Workspace[]> {
  const res = await api.get<Workspace[]>("/workspaces", {
    params: organizationId ? { organization_id: organizationId } : undefined,
  });
  return res.data;
}

export async function createWorkspace(payload: {
  organization_id: string;
  name: string;
  description?: string;
}): Promise<Workspace> {
  const res = await api.post<Workspace>("/workspaces", payload);
  return res.data;
}

export async function listProjects(workspaceId?: string): Promise<Project[]> {
  const res = await api.get<Project[]>("/projects", {
    params: workspaceId ? { workspace_id: workspaceId } : undefined,
  });
  return res.data;
}

export async function createProject(payload: {
  workspace_id: string;
  name: string;
  description?: string;
}): Promise<Project> {
  const res = await api.post<Project>("/projects", payload);
  return res.data;
}

export async function getProject(projectId: string): Promise<Project> {
  const res = await api.get<Project>(`/projects/${projectId}`);
  return res.data;
}

export async function deleteProject(projectId: string): Promise<void> {
  await api.delete(`/projects/${projectId}`);
}

export async function uploadDocument(projectId: string, file: File): Promise<SourceItem> {
  const formData = new FormData();
  formData.append("project_id", projectId);
  formData.append("file", file);
  const res = await api.post<SourceItem>("/documents/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function listSources(projectId: string): Promise<SourceItem[]> {
  const res = await api.get<SourceItem[]>("/documents/sources", {
    params: { project_id: projectId },
  });
  return res.data;
}

export async function reprocessSource(sourceId: string): Promise<SourceItem> {
  const res = await api.post<SourceItem>(`/documents/sources/${sourceId}/reprocess`);
  return res.data;
}

export async function deleteSource(sourceId: string): Promise<void> {
  await api.delete(`/documents/sources/${sourceId}`);
}

export async function hybridSearch(
  projectId: string,
  query: string,
  topK = 8
): Promise<{ query: string; results: SearchHit[] }> {
  const res = await api.post<{ query: string; results: SearchHit[] }>("/search", {
    project_id: projectId,
    query,
    top_k: topK,
  });
  return res.data;
}

export async function listChatSessions(projectId: string): Promise<ChatSession[]> {
  const res = await api.get<ChatSession[]>("/chat/sessions", {
    params: { project_id: projectId },
  });
  return res.data;
}

export async function listSessionMessages(sessionId: string): Promise<ChatMessage[]> {
  const res = await api.get<ChatMessage[]>(`/chat/sessions/${sessionId}/messages`);
  return res.data;
}

export async function deleteChatSession(sessionId: string): Promise<void> {
  await api.delete(`/chat/sessions/${sessionId}`);
}

export interface StreamChatHandlers {
  onSession?: (data: { session_id: string; title: string }) => void;
  onCitations?: (citations: ChatCitation[]) => void;
  onToken?: (text: string) => void;
  onDone?: (data: {
    session_id: string;
    message_id: string;
    token_count: number;
    latency_ms: number;
  }) => void;
  onError?: (detail: string) => void;
}

export async function streamChat(
  payload: { project_id: string; session_id?: string | null; query: string },
  handlers: StreamChatHandlers
): Promise<void> {
  let token = getAccessToken();

  const doFetch = (authToken: string | null) =>
    fetch("/api/v1/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      },
      body: JSON.stringify(payload),
    });

  let response = await doFetch(token);
  if (response.status === 401) {
    token = await refreshAccessToken();
    if (!token) {
      throw new Error("Session expired. Please sign in again.");
    }
    response = await doFetch(token);
  }

  if (!response.ok || !response.body) {
    const errText = await response.text();
    throw new Error(errText || `Chat request failed with status ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const rawEvents = buffer.split("\n\n");
    buffer = rawEvents.pop() || "";

    for (const block of rawEvents) {
      let eventName = "message";
      const dataLines: string[] = [];
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }
      if (dataLines.length === 0) continue;

      const parsed = JSON.parse(dataLines.join("\n"));
      if (eventName === "session") {
        handlers.onSession?.(parsed);
      } else if (eventName === "citations") {
        handlers.onCitations?.(parsed.citations || []);
      } else if (eventName === "token") {
        handlers.onToken?.(parsed.text || "");
      } else if (eventName === "done") {
        handlers.onDone?.(parsed);
      } else if (eventName === "error") {
        handlers.onError?.(parsed.detail || "Streaming error");
      }
    }
  }
}
