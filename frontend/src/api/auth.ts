import { api } from "./client";
import type { AuthTokens, UserMe } from "@/types";

export async function login(username: string, password: string): Promise<AuthTokens> {
  const r = await api.post<AuthTokens>("/users/login", { username, password });
  return r.data;
}

export async function register(payload: {
  username: string;
  email: string;
  password: string;
  full_name?: string;
}): Promise<AuthTokens> {
  const r = await api.post<AuthTokens>("/users/register", payload);
  return r.data;
}

export async function getMe(): Promise<UserMe> {
  const r = await api.get<UserMe>("/users/me");
  return r.data;
}

export async function logout(refresh_token: string): Promise<void> {
  await api.post("/users/logout", { refresh_token });
}


export async function changePassword(old_password: string, new_password: string) {
  return (
    await api.post("/users/me/change-password", { old_password, new_password })
  ).data;
}

export async function updateMe(body: {
  full_name?: string;
  bio?: string;
  website?: string;
  phone?: string;
  avatar_url?: string;
  is_private?: boolean;
}) {
  return (await api.put<import("@/types").UserMe>("/users/me", body)).data;
}
