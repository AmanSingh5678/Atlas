import { create } from "zustand";

interface AppState {
  activeOrganizationId: string | null;
  activeWorkspaceId: string | null;
  activeProjectId: string | null;
  setActiveOrganizationId: (id: string | null) => void;
  setActiveWorkspaceId: (id: string | null) => void;
  setActiveProjectId: (id: string | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  activeOrganizationId: null,
  activeWorkspaceId: null,
  activeProjectId: null,
  setActiveOrganizationId: (activeOrganizationId) =>
    set({ activeOrganizationId, activeWorkspaceId: null, activeProjectId: null }),
  setActiveWorkspaceId: (activeWorkspaceId) =>
    set({ activeWorkspaceId, activeProjectId: null }),
  setActiveProjectId: (activeProjectId) => set({ activeProjectId }),
}));
