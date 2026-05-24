import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Plus } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { PostGrid } from "@/components/shared/PostGrid";
import { Skeleton } from "@/components/ui/Skeleton";
import { Modal } from "@/components/ui/Modal";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { getCollections, getSaved, createCollection } from "@/api/saves";
import type { Collection } from "@/api/saves";
import type { Post } from "@/types";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function SavedPage() {
  const nav = useNavigate();
  const [collections, setCollections] = useState<Collection[]>([]);
  const [posts, setPosts] = useState<Post[] | null>(null);
  const [activeCollection, setActiveCollection] = useState<number | null>(null);
  const [open, setOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    getCollections().then(setCollections).catch(() => {});
    load(null);
  }, []);

  function load(coll: number | null) {
    setPosts(null);
    setActiveCollection(coll);
    getSaved(coll || undefined).then((d) => setPosts(d.items)).catch(() => setPosts([]));
  }

  async function onCreate() {
    if (!newName.trim()) return;
    setCreating(true);
    try {
      const c = await createCollection(newName.trim());
      setCollections((arr) => [c, ...arr]);
      setNewName("");
      setOpen(false);
      toast("Collection created", "success");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setCreating(false);
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Saved</h1>
        <button onClick={() => setOpen(true)} className="ml-auto p-1">
          <Plus className="w-5 h-5" />
        </button>
      </header>

      <div className="flex gap-2 overflow-x-auto no-scrollbar p-3 border-b border-border">
        <button
          onClick={() => load(null)}
          className={`px-3 py-1.5 rounded-full text-xs whitespace-nowrap ${
            activeCollection === null ? "bg-text text-bg" : "bg-card border border-border text-muted"
          }`}
        >
          All
        </button>
        {collections.map((c) => (
          <button
            key={c.id}
            onClick={() => load(c.id)}
            className={`px-3 py-1.5 rounded-full text-xs whitespace-nowrap ${
              activeCollection === c.id ? "bg-text text-bg" : "bg-card border border-border text-muted"
            }`}
          >
            {c.name} · {c.saves_count}
          </button>
        ))}
      </div>

      {posts === null ? (
        <div className="grid grid-cols-3 gap-1 p-1">
          {Array.from({ length: 9 }).map((_, i) => (
            <Skeleton key={i} className="aspect-square" />
          ))}
        </div>
      ) : posts.length === 0 ? (
        <div className="p-8 text-center text-muted text-sm">No saved posts yet</div>
      ) : (
        <PostGrid posts={posts} />
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="New collection">
        <div className="p-4 space-y-3">
          <Input
            placeholder="Collection name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            autoFocus
          />
          <Button full size="lg" loading={creating} disabled={!newName.trim()} onClick={onCreate}>
            Create
          </Button>
        </div>
      </Modal>
    </AppLayout>
  );
}
