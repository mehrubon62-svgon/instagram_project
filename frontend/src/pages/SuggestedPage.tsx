import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Button } from "@/components/ui/Button";
import { UserRow } from "@/components/shared/UserRow";
import { recommendedUsers } from "@/api/recommendations";
import { follow } from "@/api/users";
import type { RecommendedUser } from "@/api/recommendations";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function SuggestedPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<RecommendedUser[] | null>(null);

  useEffect(() => {
    recommendedUsers(30).then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  async function onFollow(uid: number) {
    try {
      await follow(uid);
      toast("Followed", "success");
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
        <h1 className="font-semibold text-base">Suggested for you</h1>
      </header>

      {items === null ? (
        <div className="p-3 text-muted text-sm">Loading…</div>
      ) : items.length === 0 ? (
        <div className="p-8 text-center text-muted text-sm">No suggestions yet</div>
      ) : (
        items.map((s) => (
          <div key={s.user.id}>
            <UserRow
              user={s.user}
              right={
                <Button size="sm" onClick={() => onFollow(s.user.id)}>
                  Follow
                </Button>
              }
            />
            {s.reasons.length > 0 && (
              <div className="px-16 -mt-2 pb-2 text-[11px] text-muted">
                {s.reasons[0]}
              </div>
            )}
          </div>
        ))
      )}
    </AppLayout>
  );
}
