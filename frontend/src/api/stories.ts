import { api } from "./client";
import type { Story, StoryGroup } from "@/types";

export async function getFeed() {
  return (await api.get<{ items: StoryGroup[] }>("/stories/feed")).data;
}

export async function getUserStories(userId: number): Promise<Story[]> {
  return (await api.get<Story[]>(`/users/${userId}/stories`)).data;
}

export async function viewStory(id: number): Promise<void> {
  await api.post(`/stories/${id}/view`);
}

export async function createStory(body: {
  media_url: string;
  caption?: string;
  audience?: "public" | "followers" | "close_friends";
  type?: "image" | "video";
}) {
  return (await api.post<Story>("/stories", body)).data;
}
