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


export async function getReelComments(reelId: number, offset = 0, limit = 30) {
  return (
    await api.get<{ items: import("@/types").Comment[]; total: number }>(
      `/reels/${reelId}/comments`,
      { params: { offset, limit } }
    )
  ).data;
}

export async function addReelComment(reelId: number, text: string, parent_id?: number) {
  return (
    await api.post<import("@/types").Comment>(`/reels/${reelId}/comments`, {
      text,
      parent_id,
    })
  ).data;
}
