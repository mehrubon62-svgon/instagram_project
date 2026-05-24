import { api } from "./client";
import type { PostList } from "@/types";

export async function getFeed(skip = 0, limit = 10): Promise<PostList> {
  return (await api.get<PostList>("/feed", { params: { offset: skip, limit } })).data;
}

export async function getExploreFeed(skip = 0, limit = 30): Promise<PostList> {
  return (
    await api.get<PostList>("/feed/explore", { params: { offset: skip, limit } })
  ).data;
}

export async function explorePostsTrending(skip = 0, limit = 30): Promise<PostList> {
  return (
    await api.get<PostList>("/explore/posts", { params: { offset: skip, limit } })
  ).data;
}

export async function searchAll(q: string) {
  return (await api.get("/explore/search", { params: { q } })).data as {
    users: import("@/types").User[];
    hashtags: { id: number; name: string; posts_count: number }[];
  };
}
