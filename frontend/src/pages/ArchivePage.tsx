import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, RotateCcw } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Skeleton } from "@/components/ui/Skeleton";
import { getArchived, unarchive } from "@/api/archive";
import { getMediaUrl } from "@/utils/format";
import type { Post } from "@/types";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function ArchivePage() {
  const nav = useNavigate();
  const [items, setItems] = useState<Post[] | null>(null);

  useEffect(() => {
    getArchived().then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  async function show(id: number) {
    try {
      await unarchive(id);
      setItems((arr) => arr?.filter((p) => p.id !== id) || null);
      toast("Restored to profile", "success");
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
        <h1 className="font-semibold text-base">Archive</h1>
      </header>

      {items === null ? (
        <div className="grid grid-cols-3 gap-1 p-1">
          {Array.from({ length: 9 }).map((_, i) => (
            <Skeleton key={i} className="aspect-square" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="p-8 text-center text-muted text-sm">Archive is empty</div>
      ) : (
        <div className="grid grid-cols-3 gap-1">
          {items.map((p) => (
            <div key={p.id} className="relative aspect-square bg-card">
              {p.media[0] && (
                <img
                  src={getMediaUrl(p.media[0].url)}
                  alt=""
                  className="w-full h-full object-cover"
                />
              )}
              <button
                onClick={() => show(p.id)}
                className="absolute bottom-1 right-1 bg-black/70 rounded-full p-1.5"
                title="Restore to profile"
              >
                <RotateCcw className="w-3.5 h-3.5 text-white" />
              </button>
            </div>
          ))}
        </div>
      )}
    </AppLayout>
  );
}
