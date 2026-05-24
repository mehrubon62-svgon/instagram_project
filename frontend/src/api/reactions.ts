import { api } from "./client";
import type { User } from "@/types";

export interface ReactionEntry {
  emoji: string;
  user: User;
}

export interface ReactionsList {
  items: ReactionEntry[];
  total: number;
  my_emoji: string | null;
  by_emoji: Record<string, number>;
}

export async function getPostReactions(postId: number): Promise<ReactionsList> {
  return (await api.get<ReactionsList>(`/posts/${postId}/reactions`)).data;
}

export async function reactToPost(postId: number, emoji: string): Promise<ReactionsList> {
  return (await api.post<ReactionsList>(`/posts/${postId}/reactions`, { emoji })).data;
}

export async function getReelReactions(reelId: number): Promise<ReactionsList> {
  return (await api.get<ReactionsList>(`/reels/${reelId}/reactions`)).data;
}

export async function reactToReel(reelId: number, emoji: string): Promise<ReactionsList> {
  return (await api.post<ReactionsList>(`/reels/${reelId}/reactions`, { emoji })).data;
}


export async function getStoryReactions(storyId: number): Promise<ReactionsList> {
  return (await api.get<ReactionsList>(`/stories/${storyId}/reactions`)).data;
}

export async function reactToStory(storyId: number, emoji: string): Promise<ReactionsList> {
  return (await api.post<ReactionsList>(`/stories/${storyId}/reactions`, { emoji })).data;
}
