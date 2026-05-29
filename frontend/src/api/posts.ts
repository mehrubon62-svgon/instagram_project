import { api } from "./client";
import type { Post, PostList, Comment } from "@/types";

export async function getPost(id: number): Promise<Post> {
  return (await api.get<Post>(`/posts/${id}`)).data;
}

export async function getUserPosts(userId: number, skip = 0, limit = 12): Promise<PostList> {
  return (
    await api.get<PostList>(`/users/${userId}/posts`, { params: { offset: skip, limit } })
  ).data;
}

export async function createPost(body: {
  caption?: string | null;
  location?: string | null;
  comments_disabled?: boolean;
  hide_likes?: boolean;
  is_draft?: boolean;
  media: string[]; // urls
}): Promise<Post> {
  return (await api.post<Post>("/posts", body)).data;
}

export async function uploadPostMultipart(files: File[], caption?: string): Promise<Post> {
  const fd = new FormData();
  for (const f of files) fd.append("files", f);
  if (caption) fd.append("caption", caption);
  return (await api.post<Post>("/posts/upload", fd)).data;
}

export async function deletePost(id: number): Promise<void> {
  await api.delete(`/posts/${id}`);
}

export async function toggleLike(postId: number): Promise<{ likes_count: number; is_liked: boolean }> {
  return (await api.post(`/posts/${postId}/like`)).data;
}

export async function toggleSave(postId: number): Promise<{ is_saved: boolean }> {
  return (await api.post(`/posts/${postId}/save`)).data;
}

export async function getComments(postId: number, offset = 0, limit = 30) {
  return (
    await api.get<{ items: Comment[]; total: number }>(`/posts/${postId}/comments`, {
      params: { offset, limit },
    })
  ).data;
}

export async function addComment(postId: number, text: string, parent_id?: number) {
  return (await api.post<Comment>(`/posts/${postId}/comments`, { text, parent_id })).data;
}

export async function getReplies(commentId: number) {
  return (
    await api.get<{ items: Comment[]; total: number }>(`/comments/${commentId}/replies`)
  ).data;
}

export async function archivePost(id: number) {
  await api.post(`/archive/posts/${id}`);
}


export async function pinPost(id: number) {
  await api.post(`/posts/${id}/pin`);
}

export async function unpinPost(id: number) {
  await api.delete(`/posts/${id}/pin`);
}

export async function publishDraft(id: number) {
  return (await api.post<import("@/types").Post>(`/posts/${id}/publish`)).data;
}

export async function repostPost(id: number, caption?: string) {
  return (await api.post<import("@/types").Post>(`/posts/${id}/repost`, null, { params: { caption } })).data;
}

export async function getDrafts(skip = 0, limit = 30) {
  return (
    await api.get<{ items: import("@/types").Post[]; total: number }>("/posts/drafts/me", {
      params: { offset: skip, limit },
    })
  ).data;
}

export async function getMemories() {
  return (await api.get<{ items: import("@/types").Post[]; total: number }>("/posts/memories/me")).data;
}

export async function likedComment(commentId: number) {
  return (await api.post(`/comments/${commentId}/like`)).data;
}

export async function deleteComment(id: number) {
  await api.delete(`/comments/${id}`);
}


export async function getUserReposts(userId: number, skip = 0, limit = 30) {
  return (
    await api.get<{ items: import("@/types").Post[]; total: number }>(
      `/users/${userId}/reposts`,
      { params: { offset: skip, limit } }
    )
  ).data;
}

export async function updatePost(
  id: number,
  body: {
    caption?: string;
    location?: string;
    comments_disabled?: boolean;
    hide_likes?: boolean;
  }
) {
  return (await api.put<import("@/types").Post>(`/posts/${id}`, body)).data;
}

export async function editComment(commentId: number, text: string) {
  return (
    await api.put<import("@/types").Comment>(`/comments/${commentId}`, { text })
  ).data;
}

export async function deleteCommentApi(commentId: number) {
  await api.delete(`/comments/${commentId}`);
}

export async function likeCommentApi(commentId: number) {
  return (await api.post<{ likes_count: number; is_liked: boolean }>(
    `/comments/${commentId}/like`
  )).data;
}


// getReplies already exists, no re-export needed — used directly


export async function replacePostMedia(postId: number, mediaUrls: string[]) {
  return (
    await api.put<import("@/types").Post>(`/posts/${postId}/media`, { media: mediaUrls })
  ).data;
}
