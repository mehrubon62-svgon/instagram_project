import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  Lock,
  Settings,
  Grid3x3,
  Film,
  Bookmark,
  ArrowLeft,
  Archive,
  FilePen,
  Star,
  UserPlus,
  Calendar,
  Highlighter,
  Bell,
  Repeat2,
} from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Button } from "@/components/ui/Button";
import { BottomSheet } from "@/components/ui/BottomSheet";
import { Skeleton } from "@/components/ui/Skeleton";
import { PostGrid } from "@/components/shared/PostGrid";
import { getProfile, follow, unfollow } from "@/api/users";
import { getUserPosts, getUserReposts } from "@/api/posts";
import { openDirect } from "@/api/chats";
import { listUserHighlights } from "@/api/highlights";
import { api } from "@/api/client";
import { formatCount, getMediaUrl } from "@/utils/format";
import { useAuth } from "@/store/authStore";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import type { Post, Reel, UserProfile } from "@/types";
import type { Highlight } from "@/api/highlights";

type Tab = "posts" | "reels" | "saved" | "reposts";

export default function ProfilePage() {
  const { userId: rawId } = useParams<{ userId: string }>();
  const me = useAuth((s) => s.me);
  const nav = useNavigate();
  const id = rawId === "me" ? me?.id : Number(rawId);

  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [posts, setPosts] = useState<Post[] | null>(null);
  const [reels, setReels] = useState<Reel[] | null>(null);
  const [saved, setSaved] = useState<Post[] | null>(null);
  const [reposts, setReposts] = useState<Post[] | null>(null);
  const [highlights, setHighlights] = useState<Highlight[]>([]);
  const [tab, setTab] = useState<Tab>("posts");
  const [followLoading, setFollowLoading] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    if (!id) return;
    setProfile(null);
    setPosts(null);
    setReels(null);
    setSaved(null);
    setReposts(null);
    getProfile(id).then(setProfile).catch((e) => toast(apiErrorMessage(e), "error"));
    getUserPosts(id, 0, 30).then((r) => setPosts(r.items)).catch(() => setPosts([]));
    listUserHighlights(id).then(setHighlights).catch(() => setHighlights([]));
  }, [id]);

  // lazy-load reels / saved / reposts
  useEffect(() => {
    if (tab === "reels" && reels === null && id) {
      api
        .get(`/users/${id}/reels`)
        .then((r) => setReels(r.data.items))
        .catch(() => setReels([]));
    }
    if (tab === "saved" && saved === null) {
      api
        .get("/saves", { params: { limit: 30 } })
        .then((r) => setSaved(r.data.items))
        .catch(() => setSaved([]));
    }
    if (tab === "reposts" && reposts === null && id) {
      getUserReposts(id, 0, 30)
        .then((r) => setReposts(r.items))
        .catch(() => setReposts([]));
    }
  }, [tab, id, reels, saved, reposts]);

  const isOwn = id && me && id === me.id;

  async function onFollow() {
    if (!profile) return;
    setFollowLoading(true);
    try {
      if (profile.is_following || profile.follow_status === "pending") {
        await unfollow(profile.id);
        setProfile({ ...profile, is_following: false, follow_status: null });
      } else {
        const r = await follow(profile.id);
        setProfile({
          ...profile,
          is_following: r.status === "accepted",
          follow_status: r.status,
        });
      }
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setFollowLoading(false);
    }
  }

  async function onMessage() {
    if (!profile) return;
    try {
      const c = await openDirect(profile.id);
      nav(`/chats/${c.id}`);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  return (
    <AppLayout>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        {!isOwn && (
          <button onClick={() => nav(-1)} className="-ml-1 p-1">
            <ArrowLeft className="w-5 h-5" />
          </button>
        )}
        <h1 className="font-semibold text-base flex items-center gap-1">
          {profile?.username || "…"}
          {profile?.is_verified && <span className="text-accent">✓</span>}
          {profile?.is_private && <Lock className="w-3.5 h-3.5 ml-1 text-muted" />}
        </h1>
        {isOwn && (
          <button onClick={() => setMenuOpen(true)} className="ml-auto p-2">
            <Settings className="w-5 h-5" />
          </button>
        )}
      </header>

      <div className="px-4 pt-3">
        {!profile ? (
          <div className="flex items-center gap-4">
            <Skeleton className="w-24 h-24 rounded-full" />
            <div className="space-y-2 flex-1">
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-3 w-1/3" />
            </div>
          </div>
        ) : (
          <>
            <div className="flex items-center gap-4">
              <Avatar src={profile.avatar_url} name={profile.username} size="xl" />
              <div className="grid grid-cols-3 gap-2 flex-1 text-center">
                <div>
                  <div className="font-bold">{formatCount(profile.stats.posts_count)}</div>
                  <div className="text-xs text-muted">Posts</div>
                </div>
                <Link to={`/users/${profile.id}/followers`}>
                  <div className="font-bold">{formatCount(profile.stats.followers_count)}</div>
                  <div className="text-xs text-muted">Followers</div>
                </Link>
                <Link to={`/users/${profile.id}/following`}>
                  <div className="font-bold">{formatCount(profile.stats.following_count)}</div>
                  <div className="text-xs text-muted">Following</div>
                </Link>
              </div>
            </div>
            <div className="mt-3">
              {profile.full_name && (
                <div className="text-sm font-semibold">{profile.full_name}</div>
              )}
              {profile.bio && (
                <div className="text-sm whitespace-pre-wrap">{profile.bio}</div>
              )}
              {profile.website && (
                <a href={profile.website} className="text-accent text-sm" target="_blank" rel="noreferrer">
                  {profile.website}
                </a>
              )}
            </div>

            {!isOwn ? (
              <div className="mt-4 flex gap-2">
                <Button
                  full
                  variant={profile.is_following ? "secondary" : "primary"}
                  onClick={onFollow}
                  loading={followLoading}
                >
                  {profile.follow_status === "pending"
                    ? "Requested"
                    : profile.is_following
                    ? "Following"
                    : "Follow"}
                </Button>
                <Button full variant="secondary" onClick={onMessage}>
                  Message
                </Button>
              </div>
            ) : (
              <div className="mt-4">
                <Link to="/profile/me/edit">
                  <Button variant="secondary" full>
                    Edit Profile
                  </Button>
                </Link>
              </div>
            )}
          </>
        )}
      </div>

      {/* Highlights */}
      {highlights.length > 0 && (
        <div className="flex gap-3 overflow-x-auto no-scrollbar p-3">
          {highlights.map((h) => (
            <div key={h.id} className="flex flex-col items-center gap-1 shrink-0 w-16">
              <div className="w-14 h-14 rounded-full bg-card border border-border overflow-hidden flex items-center justify-center">
                {h.cover_url ? (
                  <img src={getMediaUrl(h.cover_url)} alt="" className="w-full h-full object-cover" />
                ) : (
                  <Highlighter className="w-5 h-5 text-muted" />
                )}
              </div>
              <span className="text-[11px] truncate w-16 text-center">{h.title}</span>
            </div>
          ))}
        </div>
      )}

      <div className="mt-1 border-t border-border flex">
        <button
          onClick={() => setTab("posts")}
          className={`flex-1 py-2 flex justify-center ${
            tab === "posts" ? "border-b-2 border-text" : "text-muted"
          }`}
        >
          <Grid3x3 className="w-5 h-5" />
        </button>
        <button
          onClick={() => setTab("reels")}
          className={`flex-1 py-2 flex justify-center ${
            tab === "reels" ? "border-b-2 border-text" : "text-muted"
          }`}
        >
          <Film className="w-5 h-5" />
        </button>
        <button
          onClick={() => setTab("reposts")}
          className={`flex-1 py-2 flex justify-center ${
            tab === "reposts" ? "border-b-2 border-text" : "text-muted"
          }`}
        >
          <Repeat2 className="w-5 h-5" />
        </button>
        {isOwn && (
          <button
            onClick={() => setTab("saved")}
            className={`flex-1 py-2 flex justify-center ${
              tab === "saved" ? "border-b-2 border-text" : "text-muted"
            }`}
          >
            <Bookmark className="w-5 h-5" />
          </button>
        )}
      </div>

      <div>
        {tab === "posts" && (
          <>
            {posts === null && (
              <div className="grid grid-cols-3 gap-1 p-1">
                {Array.from({ length: 9 }).map((_, i) => (
                  <Skeleton key={i} className="aspect-square" />
                ))}
              </div>
            )}
            {posts && posts.length > 0 && <PostGrid posts={posts} />}
            {posts && posts.length === 0 && (
              <div className="p-12 text-center text-muted text-sm">
                {profile?.is_private && !isOwn && !profile.is_following
                  ? "This account is private"
                  : "No posts yet"}
              </div>
            )}
          </>
        )}
        {tab === "reels" && (
          <>
            {reels === null && (
              <div className="grid grid-cols-3 gap-1 p-1">
                {Array.from({ length: 6 }).map((_, i) => (
                  <Skeleton key={i} className="aspect-[9/16]" />
                ))}
              </div>
            )}
            {reels && reels.length > 0 && (
              <div className="grid grid-cols-3 gap-1">
                {reels.map((r) => (
                  <div key={r.id} className="relative aspect-[9/16] bg-card overflow-hidden">
                    {r.cover_url ? (
                      <img
                        src={getMediaUrl(r.cover_url)}
                        alt=""
                        className="w-full h-full object-cover"
                      />
                    ) : (
                      <video
                        src={getMediaUrl(r.video_url)}
                        muted
                        className="w-full h-full object-cover"
                      />
                    )}
                  </div>
                ))}
              </div>
            )}
            {reels && reels.length === 0 && (
              <div className="p-12 text-center text-muted text-sm">No reels yet</div>
            )}
          </>
        )}
        {tab === "reposts" && (
          <>
            {reposts === null && (
              <div className="grid grid-cols-3 gap-1 p-1">
                {Array.from({ length: 6 }).map((_, i) => (
                  <Skeleton key={i} className="aspect-square" />
                ))}
              </div>
            )}
            {reposts && reposts.length > 0 && <PostGrid posts={reposts} />}
            {reposts && reposts.length === 0 && (
              <div className="p-12 text-center text-muted text-sm">No reposts yet</div>
            )}
          </>
        )}
        {tab === "saved" && isOwn && (
          <>
            {saved === null && (
              <div className="grid grid-cols-3 gap-1 p-1">
                {Array.from({ length: 6 }).map((_, i) => (
                  <Skeleton key={i} className="aspect-square" />
                ))}
              </div>
            )}
            {saved && saved.length > 0 && <PostGrid posts={saved} />}
            {saved && saved.length === 0 && (
              <div className="p-12 text-center text-muted text-sm">Nothing saved yet</div>
            )}
          </>
        )}
      </div>

      {/* Settings menu (own profile) */}
      <BottomSheet open={menuOpen} onClose={() => setMenuOpen(false)}>
        <div className="py-2">
          {[
            { to: "/profile/me/edit", I: Settings, label: "Edit Profile" },
            { to: "/saved", I: Bookmark, label: "Saved" },
            { to: "/drafts", I: FilePen, label: "Drafts" },
            { to: "/memories", I: Calendar, label: "Memories" },
            { to: "/archive", I: Archive, label: "Archive" },
            { to: "/close-friends", I: Star, label: "Close Friends" },
            { to: "/requests", I: UserPlus, label: "Follow Requests" },
            { to: "/settings/push", I: Bell, label: "Push Notifications" },
          ].map(({ to, I, label }) => (
            <Link
              key={to}
              to={to}
              onClick={() => setMenuOpen(false)}
              className="flex items-center gap-3 px-4 py-3.5 active:bg-card"
            >
              <I className="w-5 h-5" />
              <span className="text-sm">{label}</span>
            </Link>
          ))}
        </div>
      </BottomSheet>
    </AppLayout>
  );
}
