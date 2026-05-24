import { useState } from "react";
import { BottomSheet } from "@/components/ui/BottomSheet";
import { Button } from "@/components/ui/Button";
import { createReport } from "@/api/reports";
import type { ReportReason, ReportTargetType } from "@/api/reports";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

const REASONS: { value: ReportReason; label: string }[] = [
  { value: "spam", label: "Spam" },
  { value: "nudity", label: "Nudity or sexual content" },
  { value: "hate", label: "Hate speech" },
  { value: "violence", label: "Violence" },
  { value: "bullying", label: "Bullying or harassment" },
  { value: "scam", label: "Scam or fraud" },
  { value: "self_harm", label: "Self-harm" },
  { value: "other", label: "Other" },
];

interface Props {
  open: boolean;
  onClose: () => void;
  targetType: ReportTargetType;
  targetId: number;
}

export function ReportSheet({ open, onClose, targetType, targetId }: Props) {
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit() {
    if (!reason) return;
    setLoading(true);
    try {
      await createReport({ target_type: targetType, target_id: targetId, reason, note });
      toast("Report submitted. Thank you.", "success");
      onClose();
      setReason(null);
      setNote("");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <BottomSheet open={open} onClose={onClose} title="Report">
      <div className="p-3">
        {!reason ? (
          <div>
            <div className="text-sm text-muted mb-2 px-1">Why are you reporting this?</div>
            {REASONS.map((r) => (
              <button
                key={r.value}
                onClick={() => setReason(r.value)}
                className="w-full text-left px-3 py-3.5 rounded-lg active:bg-card border-b border-border last:border-b-0"
              >
                {r.label}
              </button>
            ))}
          </div>
        ) : (
          <div className="space-y-3">
            <div className="text-sm text-muted">Reason: {reason}</div>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Add a note (optional)"
              rows={4}
              className="w-full bg-card border border-border rounded-lg p-3 text-sm outline-none focus:border-accent resize-none"
            />
            <Button full size="lg" loading={loading} onClick={submit}>
              Submit Report
            </Button>
            <Button full variant="ghost" onClick={() => setReason(null)}>
              Choose different reason
            </Button>
          </div>
        )}
      </div>
    </BottomSheet>
  );
}
