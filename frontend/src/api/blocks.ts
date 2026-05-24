import { api } from "./client";
import type { User } from "@/types";

export async function getBlocked(skip = 0, limit = 50) {
  return (
    await api.get<{ items: User[]; total: number }>("/blocks", {
      params: { offset: skip, limit },
    })
  ).data;
}

export async function blockUser(userId: number) {
  return (await api.post(`/blocks/${userId}`)).data;
}

export async function unblockUser(userId: number) {
  return (await api.delete(`/blocks/${userId}`)).data;
}
