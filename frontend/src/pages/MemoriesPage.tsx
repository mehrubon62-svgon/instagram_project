import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { PostGrid } from "@/components/shared/PostGrid";
import { getMemories } from "@/api/posts";
import type { Post } from "@/types";

export default function MemoriesPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<Post[] | null>(null);

  useEffect(() => {
    getMemories().then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Memories</h1>
      </header>

      <div className="px-3 pt-2 text-xs text-muted">
        Posts from this day in previous years.
      </div>

      {items === null ? (
        <div className="p-8 text-center text-muted">Loading…</div>
      ) : items.length === 0 ? (
        <div className="p-8 text-center text-muted text-sm">
          No memories for today
        </div>
      ) : (
        <PostGrid posts={items} />
      )}
    </AppLayout>
  );
}
