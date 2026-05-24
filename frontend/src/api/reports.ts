import { api } from "./client";

export type ReportTargetType = "post" | "comment" | "user" | "story" | "reel";
export type ReportReason =
  | "spam"
  | "nudity"
  | "hate"
  | "violence"
  | "bullying"
  | "scam"
  | "self_harm"
  | "other";

export async function createReport(body: {
  target_type: ReportTargetType;
  target_id: number;
  reason: ReportReason;
  note?: string;
}) {
  return (await api.post("/reports", body)).data;
}
