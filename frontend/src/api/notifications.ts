import { api } from "./client";
import type { NotificationList } from "@/types";

export async function getNotifications(skip = 0, limit = 30): Promise<NotificationList> {
  return (
    await api.get<NotificationList>("/notifications", { params: { offset: skip, limit } })
  ).data;
}

export async function markRead(id: number): Promise<void> {
  await api.post(`/notifications/${id}/read`);
}

export async function markAllRead(): Promise<void> {
  await api.post("/notifications/read-all");
}
