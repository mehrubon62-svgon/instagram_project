import { api } from "./client";
import type { User } from "@/types";

export async function getCloseFriends(): Promise<User[]> {
  return (await api.get<User[]>("/close-friends")).data;
}

export async function addCloseFriend(userId: number) {
  await api.post(`/close-friends/${userId}`);
}

export async function removeCloseFriend(userId: number) {
  await api.delete(`/close-friends/${userId}`);
}
