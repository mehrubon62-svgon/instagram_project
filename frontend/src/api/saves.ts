import { api } from "./client";
import type { Post } from "@/types";

export interface Collection {
  id: number;
  name: string;
  cover_url: string | null;
  saves_count: number;
  created_at: string;
}

export async function getSaved(collection_id?: number, skip = 0, limit = 30) {
  return (
    await api.get<{ items: Post[]; total: number }>("/saves", {
      params: { collection_id, offset: skip, limit },
    })
  ).data;
}

export async function getCollections(): Promise<Collection[]> {
  return (await api.get<Collection[]>("/saves/collections")).data;
}

export async function createCollection(name: string, cover_url?: string) {
  return (await api.post<Collection>("/saves/collections", { name, cover_url })).data;
}

export async function deleteCollection(id: number) {
  await api.delete(`/saves/collections/${id}`);
}

export async function updateCollection(id: number, body: { name?: string; cover_url?: string }) {
  return (await api.put<Collection>(`/saves/collections/${id}`, body)).data;
}

export async function moveSaveToCollection(post_id: number, collection_id: number | null) {
  await api.put(`/posts/${post_id}/save/collection`, { collection_id });
}
