import { api } from "./client";
import type { Post } from "@/types";

export async function getRecent(skip = 0, limit = 30) {
  return (
    await api.get<{ items: Post[]; total: number }>("/recent-views", {
      params: { offset: skip, limit },
    })
  ).data;
}

export async function clearRecent() {
  await api.delete("/recent-views");
}
