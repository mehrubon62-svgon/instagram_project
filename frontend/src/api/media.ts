import { api } from "./client";

export async function uploadFile(file: File): Promise<{ url: string }> {
  const fd = new FormData();
  fd.append("file", file);
  const r = await api.post<{ url: string }>("/media/upload", fd);
  return r.data;
}
