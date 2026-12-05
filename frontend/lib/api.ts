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
