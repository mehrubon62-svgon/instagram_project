import { create } from "zustand";

export type ToastKind = "success" | "error" | "info";
export interface Toast {
  id: number;
  kind: ToastKind;
  text: string;
}

interface ToastState {
  items: Toast[];
  push: (text: string, kind?: ToastKind) => void;
  remove: (id: number) => void;
}

export const useToast = create<ToastState>((set) => ({
  items: [],
  push: (text, kind = "info") => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    set((s) => ({ items: [...s.items, { id, kind, text }] }));
    setTimeout(() => set((s) => ({ items: s.items.filter((t) => t.id !== id) })), 3000);
  },
  remove: (id) => set((s) => ({ items: s.items.filter((t) => t.id !== id) })),
}));

export function toast(text: string, kind: ToastKind = "info") {
  useToast.getState().push(text, kind);
}
