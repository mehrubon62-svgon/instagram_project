import { api } from "./client";

export interface ShareTargets {
  chat_ids?: number[];
  user_ids?: number[];
  text?: string;
}

export async function sharePost(postId: number, targets: ShareTargets) {
  return (await api.post<{ sent: number[] }>(`/chats/share/post/${postId}`, targets))
    .data;
}

export async function shareReel(reelId: number, targets: ShareTargets) {
  return (await api.post<{ sent: number[] }>(`/chats/share/reel/${reelId}`, targets))
    .data;
}
