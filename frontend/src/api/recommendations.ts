import { api } from "./client";
import type { Post, User } from "@/types";

export interface ScoredPost {
  post: Post;
  score: number;
  reasons: string[];
}

export interface RecommendedUser {
  user: User;
  score: number;
  mutual_followers: number;
  common_interests: string[];
  reasons: string[];
}

export async function recommendedPosts(limit = 20): Promise<{ items: ScoredPost[] }> {
  return (await api.get<{ items: ScoredPost[] }>("/recommendations/posts", { params: { limit } })).data;
}

export async function similarPosts(postId: number, limit = 20) {
  return (
    await api.get<{ items: ScoredPost[] }>(`/recommendations/posts/similar/${postId}`, {
      params: { limit },
    })
  ).data;
}

export async function recommendedUsers(limit = 20): Promise<{ items: RecommendedUser[] }> {
  return (await api.get<{ items: RecommendedUser[] }>("/recommendations/users", { params: { limit } })).data;
}

export async function whyRecommended(postId: number) {
  return (await api.get(`/recommendations/posts/${postId}/why`)).data as {
    post_id: number;
    score: number;
    reasons: string[];
    your_top_interests: [string, number][];
    embedding_backend: string;
  };
}
