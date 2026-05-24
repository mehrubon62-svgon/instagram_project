import { api } from "./client";
import type { User } from "@/types";

export interface PhotoTag {
  id: number;
  media_id: number;
  user: User;
  x: number | null;
  y: number | null;
}

export async function getMediaTags(mediaId: number): Promise<PhotoTag[]> {
  return (await api.get<PhotoTag[]>(`/photo-tags/media/${mediaId}`)).data;
}

export async function tagOnMedia(mediaId: number, body: { user_id: number; x?: number; y?: number }) {
  return (await api.post<PhotoTag>(`/photo-tags/media/${mediaId}`, body)).data;
}

export async function removeTag(tagId: number) {
  await api.delete(`/photo-tags/${tagId}`);
}
