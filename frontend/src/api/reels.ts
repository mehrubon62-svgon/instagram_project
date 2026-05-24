import { api } from "./client";
import type { Reel } from "@/types";

export async function getReels(skip = 0, limit = 5) {
  return (
    await api.get<{ items: Reel[]; total: number }>("/reels", {
      params: { offset: skip, limit },
    })
  ).data;
}

export async function viewReel(id: number) {
  await api.post(`/reels/${id}/view`);
}

export async function likeReel(id: number) {
  return (await api.post(`/reels/${id}/like`)).data;
}
