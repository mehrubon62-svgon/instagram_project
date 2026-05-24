import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { PostGrid } from "@/components/shared/PostGrid";
import { Skeleton } from "@/components/ui/Skeleton";
import { api } from "@/api/client";
import type { Post } from "@/types";

export default function HashtagPage() {
  const { name } = useParams<{ name: string }>();
  const nav = useNavigate();
  const [info, setInfo] = useState<{ name: string; posts_count: number } | null>(null);
  const [posts, setPosts] = useState<Post[] | null>(null);

  useEffect(() => {
    if (!name) return;
    api.get(`/hashtags/${name}`).then((r) => setInfo(r.data)).catch(() => {});
    api
      .get(`/hashtags/${name}/posts`)
      .then((r) => setPosts(r.data.items))
      .catch(() => setPosts([]));
  }, [name]);

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">#{name}</h1>
      </header>
      {info && (
        <div className="px-3 py-2 text-xs text-muted">{info.posts_count} posts</div>
      )}
      {posts === null ? (
        <div className="grid grid-cols-3 gap-1 p-1">
          {Array.from({ length: 9 }).map((_, i) => (
            <Skeleton key={i} className="aspect-square" />
          ))}
        </div>
      ) : posts.length === 0 ? (
        <div className="p-8 text-center text-muted">No posts</div>
      ) : (
        <PostGrid posts={posts} />
      )}
    </AppLayout>
  );
}
