import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { UserRow } from "@/components/shared/UserRow";
import { Button } from "@/components/ui/Button";
import { acceptRequest, getRequests, rejectRequest } from "@/api/follows";
import type { FollowRequestItem } from "@/api/follows";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function RequestsPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<FollowRequestItem[] | null>(null);

  useEffect(() => {
    getRequests().then(setItems).catch(() => setItems([]));
  }, []);

  async function accept(followId: number) {
    try {
      await acceptRequest(followId);
      setItems((arr) => arr?.filter((r) => r.follow_id !== followId) || null);
      toast("Accepted", "success");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function reject(followId: number) {
    try {
      await rejectRequest(followId);
      setItems((arr) => arr?.filter((r) => r.follow_id !== followId) || null);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Follow Requests</h1>
      </header>

      {items === null ? (
        <div className="p-3 text-muted text-sm">Loading…</div>
      ) : items.length === 0 ? (
        <div className="p-8 text-center text-muted text-sm">No pending requests</div>
      ) : (
        items.map((r) => (
          <UserRow
            key={r.follow_id}
            user={r.user}
            right={
              <div className="flex gap-2">
                <Button size="sm" onClick={() => accept(r.follow_id)}>
                  Accept
                </Button>
                <Button size="sm" variant="secondary" onClick={() => reject(r.follow_id)}>
                  Decline
                </Button>
              </div>
            }
          />
        ))
      )}
    </AppLayout>
  );
}
