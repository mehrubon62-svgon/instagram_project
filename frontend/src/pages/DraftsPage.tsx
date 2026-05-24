import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Button } from "@/components/ui/Button";
import { Skeleton } from "@/components/ui/Skeleton";
import { getDrafts, publishDraft, deletePost } from "@/api/posts";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import { getMediaUrl } from "@/utils/format";
import type { Post } from "@/types";

export default function DraftsPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<Post[] | null>(null);

  useEffect(() => {
    getDrafts().then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  async function publish(id: number) {
    try {
      await publishDraft(id);
      setItems((arr) => arr?.filter((p) => p.id !== id) || null);
      toast("Published", "success");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function remove(id: number) {
    try {
      await deletePost(id);
      setItems((arr) => arr?.filter((p) => p.id !== id) || null);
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
        <h1 className="font-semibold text-base">Drafts</h1>
      </header>

      {items === null ? (
        <div className="p-3 space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="p-8 text-center text-muted text-sm">No drafts</div>
      ) : (
        <div className="divide-y divide-border">
          {items.map((p) => (
            <div key={p.id} className="flex gap-3 p-3 items-center">
              {p.media[0] && (
                <img
                  src={getMediaUrl(p.media[0].url)}
                  alt=""
                  className="w-16 h-16 object-cover rounded"
                />
              )}
              <div className="flex-1 min-w-0 text-sm truncate">{p.caption || "No caption"}</div>
              <div className="flex flex-col gap-1">
                <Button size="sm" onClick={() => publish(p.id)}>
                  Publish
                </Button>
                <Button size="sm" variant="ghost" onClick={() => remove(p.id)}>
                  Delete
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
