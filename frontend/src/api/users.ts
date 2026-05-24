import { api } from "./client";
import type { User, UserProfile } from "@/types";

export async function getProfile(userId: number): Promise<UserProfile> {
  return (await api.get<UserProfile>(`/users/${userId}`)).data;
}

export async function searchUsers(q: string): Promise<User[]> {
  return (await api.get<User[]>("/users/search", { params: { q } })).data;
}

export async function follow(userId: number) {
  return (await api.post(`/follows/${userId}`)).data as {
    detail: string;
    status: "pending" | "accepted";
  };
}

export async function unfollow(userId: number) {
  await api.delete(`/follows/${userId}`);
}

export async function getFollowers(userId: number, skip = 0, limit = 30) {
  return (
    await api.get<{ items: User[]; total: number }>(`/users/${userId}/followers`, {
      params: { offset: skip, limit },
    })
  ).data;
}

export async function getFollowing(userId: number, skip = 0, limit = 30) {
  return (
    await api.get<{ items: User[]; total: number }>(`/users/${userId}/following`, {
      params: { offset: skip, limit },
    })
  ).data;
}
