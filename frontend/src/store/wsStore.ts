import { create } from "zustand";
import { API_URL, tokens } from "@/api/client";

type Listener = (event: string, data: unknown) => void;

interface WSState {
  socket: WebSocket | null;
  status: "idle" | "connecting" | "open" | "closed";
  attempts: number;
  listeners: Set<Listener>;
  unreadNotifications: number;
  setUnread: (n: number) => void;
  bumpUnread: () => void;
  resetUnread: () => void;
  connect: () => void;
  disconnect: () => void;
  send: (event: string, data?: unknown) => void;
  subscribe: (l: Listener) => () => void;
}

let pingTimer: number | null = null;

export const useWS = create<WSState>((set, get) => ({
  socket: null,
  status: "idle",
  attempts: 0,
  listeners: new Set(),
  unreadNotifications: 0,

  setUnread(n) {
    set({ unreadNotifications: Math.max(0, n) });
  },
  bumpUnread() {
    set((s) => ({ unreadNotifications: s.unreadNotifications + 1 }));
  },
  resetUnread() {
    set({ unreadNotifications: 0 });
  },

  connect() {
    const token = tokens.access();
    if (!token) return;
    const cur = get().socket;
    if (cur && (cur.readyState === WebSocket.OPEN || cur.readyState === WebSocket.CONNECTING)) {
      return;
    }
    const wsUrl = API_URL.replace(/^http/, "ws") + "/ws?token=" + encodeURIComponent(token);
    const socket = new WebSocket(wsUrl);
    set({ socket, status: "connecting" });

    socket.addEventListener("open", () => {
      set({ status: "open", attempts: 0 });
      if (pingTimer) clearInterval(pingTimer);
      pingTimer = window.setInterval(() => {
        if (socket.readyState === WebSocket.OPEN) {
          socket.send(JSON.stringify({ event: "ping" }));
        }
      }, 30_000);
    });

    socket.addEventListener("message", (ev) => {
      try {
        const payload = JSON.parse(ev.data) as { event: string; data: unknown };
        for (const l of get().listeners) l(payload.event, payload.data);
        if (payload.event === "notification:new") get().bumpUnread();
      } catch {
        // ignore
      }
    });

    socket.addEventListener("close", () => {
      set({ status: "closed", socket: null });
      if (pingTimer) {
        clearInterval(pingTimer);
        pingTimer = null;
      }
      const { attempts } = get();
      if (attempts < 5 && tokens.access()) {
        const delay = Math.min(30_000, 1000 * Math.pow(2, attempts));
        set({ attempts: attempts + 1 });
        setTimeout(() => get().connect(), delay);
      }
    });

    socket.addEventListener("error", () => {
      try { socket.close(); } catch { /* noop */ }
    });
  },

  disconnect() {
    const s = get().socket;
    if (s) try { s.close(); } catch { /* noop */ }
    if (pingTimer) {
      clearInterval(pingTimer);
      pingTimer = null;
    }
    set({ socket: null, status: "closed", attempts: 0 });
  },

  send(event, data) {
    const s = get().socket;
    if (s && s.readyState === WebSocket.OPEN) {
      s.send(JSON.stringify({ event, data: data ?? {} }));
    }
  },

  subscribe(l) {
    get().listeners.add(l);
    return () => get().listeners.delete(l);
  },
}));
