import { create } from "zustand";

interface User {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string | null;
}

interface AuthStore {
  user: User | null;
  workspaceSlug: string;
  setUser: (user: User | null) => void;
  setWorkspaceSlug: (slug: string) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthStore>((set) => ({
  user: null,
  workspaceSlug: "flagflow-demo",
  setUser: (user) => set({ user }),
  setWorkspaceSlug: (slug) => set({ workspaceSlug: slug }),
  logout: () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
    }
    set({ user: null });
  },
}));
