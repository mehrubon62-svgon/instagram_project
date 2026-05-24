import { api } from "./client";

export interface PushSubscriptionOut {
  id: number;
  endpoint: string;
  user_agent: string | null;
  created_at: string;
}

export async function getPublicKey(): Promise<string> {
  const r = await api.get<{ public_key: string }>("/push/public-key");
  return r.data.public_key;
}

export async function subscribe(payload: {
  endpoint: string;
  keys: { p256dh: string; auth: string };
}) {
  return (await api.post("/push/subscribe", payload)).data;
}

export async function unsubscribe(endpoint: string) {
  await api.delete("/push/subscribe", { params: { endpoint } });
}

export async function listMine(): Promise<PushSubscriptionOut[]> {
  return (await api.get<PushSubscriptionOut[]>("/push/me")).data;
}

export async function testPush(): Promise<{ sent: number }> {
  return (await api.post<{ sent: number }>("/push/test")).data;
}
