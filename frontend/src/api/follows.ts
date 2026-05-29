import { api } from "./client";
import type { User } from "@/types";

export interface FollowRequestItem {
  follow_id: number;
  user: User;
}

export async function getRequests(): Promise<FollowRequestItem[]> {
  return (await api.get<FollowRequestItem[]>("/follows/me/requests")).data;
}

export async function acceptRequest(followId: number) {
  await api.post(`/follows/requests/${followId}/accept`);
}

export async function rejectRequest(followId: number) {
  await api.post(`/follows/requests/${followId}/reject`);
}


export async function getMutualFollowers(): Promise<{ items: User[]; total: number }> {
  return (await api.get<{ items: User[]; total: number }>("/follows/me/mutual"))
    .data;
}
