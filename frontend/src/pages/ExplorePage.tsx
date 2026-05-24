import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Search } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { explorePostsTrending, searchAll } from "@/api/feed";
import { recommendedUsers } from "@/api/recommendations";
import { clearRecent, getRecent } from "@/api/recentViews";
import { PostGrid } from "@/components/shared/PostGrid";
import { UserRow } from "@/components/shared/UserRow";
import { Skeleton } from "@/components/ui/Skeleton";
import { Avatar } from "@/components/ui/Avatar";
import { useDebounce } from "@/hooks/useDebounce";
import type { Post, User } from "@/types";
import type { RecommendedUser } from "@/api/recommendations";
import { toast } from "@/store/toastStore";

export default function ExplorePage() {
  const [q, setQ] = useState("");
  const dq = useDebounce(q, 300);
  const [posts, setPosts] = useState<Post[] | null>(null);
  const [recent, setRecent] = useState<Post[]>([]);
  const [suggested, setSuggested] = useState<RecommendedUser[]>([]);
  const [results, setResults] = useState<{
    users: User[];
    hashtags: { id: number; name: string; posts_count: number }[];
  } | null>(null);
  const [tab, setTab] = useState<"users" | "hashtags">("users");

  useEffect(() => {
    if (dq.trim() === "") {
      setResults(null);
      explorePostsTrending(0, 30).then((d) => setPosts(d.items));
      getRecent(0, 12).then((d) => setRecent(d.items)).catch(() => {});
      recommendedUsers(8).then((d) => setSuggested(d.items)).catch(() => {});
      return;
    }
    searchAll(dq).then(setResults).catch(() => setResults({ users: [], hashtags: [] }));
  }, [dq]);

  async function clearAllRecent() {
    try {
      await clearRecent();
      setRecent([]);
      toast("History cleared", "success");
    } catch { /* noop */ }
  }

  return (
    <AppLayout>
      <div className="sticky top-0 z-30 bg-bg border-b border-border p-3">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search"
            className="w-full h-10 pl-9 pr-3 rounded-lg bg-card border border-border focus:border-accent outline-none text-sm"
          />
        </div>
        {results && (
          <div className="flex gap-1 mt-2">
            <button
              onClick={() => setTab("users")}
              className={`flex-1 py-2 text-sm rounded ${
                tab === "users" ? "bg-card font-semibold" : "text-muted"
              }`}
            >
              Accounts ({results.users.length})
            </button>
            <button
              onClick={() => setTab("hashtags")}
              className={`flex-1 py-2 text-sm rounded ${
                tab === "hashtags" ? "bg-card font-semibold" : "text-muted"
              }`}
            >
              Hashtags ({results.hashtags.length})
            </button>
          </div>
        )}
      </div>

      {!results && (
        <>
          {recent.length > 0 && (
            <div className="border-b border-border">
              <div className="px-3 pt-3 pb-1 flex items-center">
                <div className="text-xs uppercase text-muted">Recently viewed</div>
                <button onClick={clearAllRecent} className="ml-auto text-xs text-accent">
                  Clear
                </button>
              </div>
              <div className="grid grid-cols-3 gap-1 p-1">
                {recent.slice(0, 6).map((p) => (
                  <Link
                    key={p.id}
                    to={`/posts/${p.id}`}
                    className="aspect-square bg-card overflow-hidden"
                  >
                    {p.media[0] && (
                      <img
                        src={p.media[0].url.startsWith("http") ? p.media[0].url : `${import.meta.env.VITE_API_URL || ""}${p.media[0].url}`}
                        alt=""
                        className="w-full h-full object-cover"
                      />
                    )}
                  </Link>
                ))}
              </div>
            </div>
          )}

          {suggested.length > 0 && (
            <div className="border-b border-border py-2">
              <div className="px-3 pt-1 pb-2 text-xs uppercase text-muted">
                Suggested for you
              </div>
              <div className="flex gap-3 overflow-x-auto no-scrollbar px-3">
                {suggested.map((s) => (
                  <Link
                    key={s.user.id}
                    to={`/profile/${s.user.id}`}
                    className="flex flex-col items-center w-24 shrink-0 bg-card border border-border rounded-lg p-2"
                  >
                    <Avatar src={s.user.avatar_url} name={s.user.username} size="lg" />
                    <div className="text-[11px] truncate w-20 text-center mt-1 font-semibold">
                      {s.user.username}
                    </div>
                    {s.mutual_followers > 0 && (
                      <div className="text-[10px] text-muted text-center">
                        {s.mutual_followers} mutual
                      </div>
                    )}
                  </Link>
                ))}
              </div>
            </div>
          )}

          {posts === null && (
            <div className="grid grid-cols-3 gap-1 p-1">
              {Array.from({ length: 12 }).map((_, i) => (
                <Skeleton key={i} className="aspect-square" />
              ))}
            </div>
          )}
          {posts && posts.length > 0 && <PostGrid posts={posts} />}
          {posts && posts.length === 0 && (
            <div className="p-8 text-center text-muted">No posts to show</div>
          )}
        </>
      )}

      {results && (
        <div>
          {tab === "users" &&
            (results.users.length > 0 ? (
              results.users.map((u) => <UserRow key={u.id} user={u} />)
            ) : (
              <div className="p-8 text-center text-muted">No accounts found</div>
            ))}
          {tab === "hashtags" &&
            (results.hashtags.length > 0 ? (
              results.hashtags.map((h) => (
                <Link
                  key={h.id}
                  to={`/hashtags/${h.name}`}
                  className="flex items-center gap-3 px-3 py-3 border-b border-border"
                >
                  <div className="w-10 h-10 rounded-full bg-card flex items-center justify-center">
                    #
                  </div>
                  <div>
                    <div className="text-sm font-semibold">#{h.name}</div>
                    <div className="text-xs text-muted">{h.posts_count} posts</div>
                  </div>
                </Link>
              ))
            ) : (
              <div className="p-8 text-center text-muted">No hashtags found</div>
            ))}
        </div>
      )}
    </AppLayout>
  );
}
