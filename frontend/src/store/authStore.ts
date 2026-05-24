import { create } from "zustand";
import { tokens } from "@/api/client";
import { getMe, login, register } from "@/api/auth";
import type { UserMe } from "@/types";

interface AuthState {
  me: UserMe | null;
  loading: boolean;
  hasToken: boolean;
  hydrate: () => Promise<void>;
  signIn: (username: string, password: string) => Promise<void>;
  signUp: (data: {
    username: string;
    email: string;
    password: string;
    full_name?: string;
  }) => Promise<void>;
  signOut: () => void;
}

export const useAuth = create<AuthState>((set) => ({
  me: null,
  loading: true,
  hasToken: !!tokens.access(),

  async hydrate() {
    if (!tokens.access()) {
      set({ loading: false, me: null, hasToken: false });
      return;
    }
    try {
      const me = await getMe();
      set({ me, loading: false, hasToken: true });
    } catch {
      tokens.clear();
      set({ me: null, loading: false, hasToken: false });
    }
  },

  async signIn(username, password) {
    const t = await login(username, password);
    tokens.set(t.access_token, t.refresh_token);
    const me = await getMe();
    set({ me, hasToken: true });
  },

  async signUp(data) {
    const t = await register(data);
    tokens.set(t.access_token, t.refresh_token);
    const me = await getMe();
    set({ me, hasToken: true });
  },

  signOut() {
    tokens.clear();
    set({ me: null, hasToken: false });
  },
}));

if (typeof window !== "undefined") {
  window.addEventListener("auth:logout", () => {
    useAuth.getState().signOut();
  });
}
