import { api } from "./client";
import type { Post } from "@/types";

export async function getArchived(skip = 0, limit = 30) {
  return (
    await api.get<{ items: Post[]; total: number }>("/archive/posts", {
      params: { offset: skip, limit },
    })
  ).data;
}

export async function archive(postId: number) {
  await api.post(`/archive/posts/${postId}`);
}

export async function unarchive(postId: number) {
  await api.delete(`/archive/posts/${postId}`);
}
