import { api } from "./client";
import type { Chat, Message } from "@/types";

export async function getChats() {
  return (await api.get<{ items: Chat[]; total: number }>("/chats")).data;
}

export async function getChat(chatId: number): Promise<Chat> {
  return (await api.get<Chat>(`/chats/${chatId}`)).data;
}

export async function openDirect(userId: number): Promise<Chat> {
  return (await api.post<Chat>(`/chats/with/${userId}`)).data;
}

export async function getMessages(chatId: number, before_id?: number, limit = 50) {
  return (
    await api.get<{ items: Message[]; total: number }>(`/chats/${chatId}/messages`, {
      params: { before_id, limit },
    })
  ).data;
}

export async function sendMessage(
  chatId: number,
  body: { text?: string; media_url?: string; reply_to_id?: number }
) {
  return (await api.post<Message>(`/chats/${chatId}/messages`, body)).data;
}

export async function readChat(chatId: number) {
  await api.post(`/chats/${chatId}/read`);
}

export async function uploadChatFile(
  chatId: number,
  file: File,
  content_type: "image" | "video" | "voice" | "file" = "file"
) {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("content_type", content_type);
  return (await api.post<Message>(`/chats/${chatId}/messages/upload`, fd)).data;
}

export async function createGroup(name: string, member_ids: number[]) {
  return (await api.post<Chat>("/chats/groups", { name, member_ids })).data;
}


export async function leaveGroup(chatId: number) {
  await api.post(`/chats/${chatId}/leave`);
}

export async function deleteGroup(chatId: number) {
  await api.delete(`/chats/${chatId}`);
}

export async function updateGroup(chatId: number, body: { name?: string; avatar_url?: string }) {
  return (await api.put<Chat>(`/chats/${chatId}`, body)).data;
}

export async function addMembers(chatId: number, member_ids: number[]) {
  return (await api.post<Chat>(`/chats/${chatId}/members`, { member_ids })).data;
}

export async function kickMember(chatId: number, userId: number) {
  await api.delete(`/chats/${chatId}/members/${userId}`);
}

export async function setMemberRole(chatId: number, userId: number, role: "admin" | "member") {
  await api.post(`/chats/${chatId}/members/${userId}/role`, { role });
}

export async function deleteMessage(messageId: number) {
  await api.delete(`/chats/messages/${messageId}`);
}

export async function getReactions(messageId: number) {
  return (
    await api.get<{ items: { emoji: string; user: import("@/types").User }[]; total: number }>(
      `/chats/messages/${messageId}/reactions`
    )
  ).data;
}

export async function toggleReaction(messageId: number, emoji: string) {
  return (
    await api.post<{ items: { emoji: string; user: import("@/types").User }[]; total: number }>(
      `/chats/messages/${messageId}/reactions`,
      { emoji }
    )
  ).data;
}
