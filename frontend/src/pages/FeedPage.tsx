import { useCallback, useState } from "react";
import { AppLayout } from "@/components/shared/AppLayout";
import { StoriesBar } from "@/components/shared/StoriesBar";
import { PostCard } from "@/components/shared/PostCard";
import { PullIndicator } from "@/components/shared/PullIndicator";
import { Skeleton } from "@/components/ui/Skeleton";
import { getFeed } from "@/api/feed";
import { recommendedPosts } from "@/api/recommendations";
import { useInfiniteScroll } from "@/hooks/useInfiniteScroll";
import { usePullToRefresh } from "@/hooks/usePullToRefresh";
import type { Post } from "@/types";

type Tab = "following" | "foryou";

export default function FeedPage() {
  const [tab, setTab] = useState<Tab>("following");
  const [storiesKey, setStoriesKey] = useState(0);

  const fetcher = useCallback(
    async ({ skip, limit }: { skip: number; limit: number }) => {
      if (tab === "foryou") {
        // Recommendations returns ScoredPost — extract the post
        if (skip > 0) return []; // /recommendations/posts has no pagination — single batch
        const r = await recommendedPosts(limit * 3);
        return r.items.map((s) => s.post);
      }
      const r = await getFeed(skip, limit);
      return r.items;
    },
    [tab]
  );

  const { items, loading, hasMore, sentinelRef, refresh } = useInfiniteScroll<Post>({
    fetcher,
    limit: 10,
    deps: [tab],
  });

  async function handleRefresh() {
    setStoriesKey((k) => k + 1);
    await refresh();
  }

  const ptr = usePullToRefresh({
    onRefresh: handleRefresh,
  });

  return (
    <AppLayout onRefresh={handleRefresh}>
      <div className="relative">
        <PullIndicator pull={ptr.pull} refreshing={ptr.refreshing} ready={ptr.ready} />
        <div
          style={{
            transform: ptr.refreshing
              ? "translateY(50px)"
              : ptr.pull > 0
              ? `translateY(${ptr.pull}px)`
              : undefined,
            transition: ptr.refreshing ? "transform 0.2s" : undefined,
          }}
        >
          <StoriesBar key={storiesKey} />

          {/* Feed tabs */}
          <div className="sticky top-12 z-30 bg-bg/95 backdrop-blur border-b border-border flex">
            {[
              { v: "following" as Tab, label: "Following" },
              { v: "foryou" as Tab, label: "For You" },
            ].map((t) => (
              <button
                key={t.v}
                onClick={() => setTab(t.v)}
                className={`flex-1 py-3 text-sm transition-colors ${
                  tab === t.v
                    ? "text-text font-semibold border-b-2 border-text"
                    : "text-muted"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div>
            {items.map((p) => (
              <PostCard key={p.id} post={p} />
            ))}
            {loading && items.length === 0 && (
              <div className="space-y-4 p-3">
                {Array.from({ length: 3 }).map((_, i) => (
                  <div key={i} className="space-y-2">
                    <div className="flex gap-2 items-center">
                      <Skeleton className="w-8 h-8 rounded-full" />
                      <Skeleton className="w-24 h-3" />
                    </div>
                    <Skeleton className="aspect-square w-full" />
                    <Skeleton className="h-3 w-1/3" />
                  </div>
                ))}
              </div>
            )}
            {!loading && items.length === 0 && (
              <div className="p-8 text-center text-muted">
                {tab === "following"
                  ? "Your feed is empty. Follow people to see their posts here."
                  : "No recommendations yet. Try liking a few posts."}
              </div>
            )}
            <div ref={sentinelRef} className="h-8" />
            {!hasMore && items.length > 0 && (
              <div className="text-center text-xs text-muted py-4">
                {tab === "following" ? "No more posts" : "End of recommendations"}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
