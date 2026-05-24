import { api } from "./client";
import type { Story } from "@/types";

export interface Highlight {
  id: number;
  title: string;
  cover_url: string | null;
  stories: Story[];
}

export async function listUserHighlights(userId: number): Promise<Highlight[]> {
  return (await api.get<Highlight[]>(`/users/${userId}/highlights`)).data;
}

export async function createHighlight(body: { title: string; cover_url?: string; story_ids: number[] }) {
  return (await api.post<Highlight>("/stories/highlights", body)).data;
}

export async function deleteHighlight(id: number) {
  await api.delete(`/stories/highlights/${id}`);
}
