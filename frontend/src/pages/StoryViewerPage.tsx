import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Eye, Globe, Lock, Star, X, SmilePlus } from "lucide-react";
import { Avatar } from "@/components/ui/Avatar";
import { getUserStories, viewStory } from "@/api/stories";
import { getStoryReactions, reactToStory } from "@/api/reactions";
import { ReactionPicker } from "@/components/shared/ReactionPicker";
import { api } from "@/api/client";
import type { Story, User } from "@/types";
import { formatDate, getMediaUrl } from "@/utils/format";
import { toast } from "@/store/toastStore";

const STORY_DURATION = 5000;

export default function StoryViewerPage() {
  const { userId } = useParams<{ userId: string }>();
  const id = Number(userId);
  const nav = useNavigate();

  const [stories, setStories] = useState<Story[]>([]);
  const [author, setAuthor] = useState<User | null>(null);
  const [idx, setIdx] = useState(0);
  const [progress, setProgress] = useState(0);
  const timerRef = useRef<number | null>(null);
  const [viewers, setViewers] = useState<{ user: User; viewed_at: string }[] | null>(null);
  const [showViewers, setShowViewers] = useState(false);

  // Reactions
  const [myEmoji, setMyEmoji] = useState<string | null>(null);
  const [byEmoji, setByEmoji] = useState<Record<string, number>>({});
  const [pickerOpen, setPickerOpen] = useState(false);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (!id) return;
    api.get(`/users/${id}`).then((r) => setAuthor(r.data));
    getUserStories(id).then((arr) => {
      setStories(arr);
      const firstUnviewed = arr.findIndex((s) => !s.is_viewed);
      setIdx(firstUnviewed >= 0 ? firstUnviewed : 0);
    });
  }, [id]);

  // Progress bar + auto-advance. Pauses while picker / viewers are open
  useEffect(() => {
    const cur = stories[idx];
    if (!cur) return;
    viewStory(cur.id).catch(() => {});
    setProgress(0);
    setMyEmoji(null);
    setByEmoji({});
    getStoryReactions(cur.id)
      .then((r) => {
        setMyEmoji(r.my_emoji);
        setByEmoji(r.by_emoji);
      })
      .catch(() => {});

    if (timerRef.current) clearInterval(timerRef.current);
    const start = Date.now();
    timerRef.current = window.setInterval(() => {
      if (paused) return;
      const elapsed = Date.now() - start;
      const p = Math.min(100, (elapsed / STORY_DURATION) * 100);
      setProgress(p);
      if (p >= 100) next();
    }, 50);
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx, stories.length, paused]);

  function next() {
    if (idx < stories.length - 1) setIdx((i) => i + 1);
    else nav(-1);
  }

  function prev() {
    if (idx > 0) setIdx((i) => i - 1);
  }

  async function loadViewers() {
    const cur = stories[idx];
    if (!cur) return;
    try {
      const r = await api.get(`/stories/${cur.id}/viewers`);
      setViewers(r.data.items);
      setShowViewers(true);
      setPaused(true);
    } catch {
      // not author
    }
  }

  async function onReact(emoji: string) {
    const cur = stories[idx];
    if (!cur) return;
    try {
      const r = await reactToStory(cur.id, emoji);
      setMyEmoji(r.my_emoji);
      setByEmoji(r.by_emoji);
      setPickerOpen(false);
      setPaused(false);
      toast(`Reacted ${emoji}`, "success");
    } catch {
      toast("Failed to react", "error");
    }
  }

  if (stories.length === 0)
    return (
      <div className="min-h-screen bg-black flex items-center justify-center text-white">
        Loading…
      </div>
    );

  const cur = stories[idx];
  const audIcon =
    cur.audience === "close_friends" ? Star : cur.audience === "followers" ? Lock : Globe;
  const Icon = audIcon;
  const totalReactions = Object.values(byEmoji).reduce((a, b) => a + b, 0);

  return (
    <div className="fixed inset-0 z-50 bg-black">
      <div className="relative w-full h-full max-w-app mx-auto">
        {/* Progress bars */}
        <div className="absolute top-2 left-2 right-2 flex gap-1 z-10">
          {stories.map((_, i) => (
            <div key={i} className="flex-1 h-0.5 bg-white/30 rounded-full overflow-hidden">
              <div
                className="h-full bg-white"
                style={{ width: i < idx ? "100%" : i === idx ? `${progress}%` : "0%" }}
              />
            </div>
          ))}
        </div>

        {/* Header */}
        <div className="absolute top-5 left-3 right-3 flex items-center gap-2 z-10">
          <Avatar src={author?.avatar_url} name={author?.username} size="sm" />
          <div className="text-white text-sm font-semibold">{author?.username}</div>
          <div className="text-white/70 text-xs">{formatDate(cur.created_at)}</div>
          <div className="ml-1 text-white/70">
            <Icon className="w-3.5 h-3.5" />
          </div>
          <button onClick={() => nav(-1)} className="ml-auto p-1 text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Media */}
        <div className="absolute inset-0 flex items-center justify-center">
          {cur.type === "video" ? (
            <video
              key={cur.id}
              src={getMediaUrl(cur.media_url)}
              autoPlay
              muted
              playsInline
              className="max-w-full max-h-full"
            />
          ) : (
            <img src={getMediaUrl(cur.media_url)} alt="" className="max-w-full max-h-full" />
          )}
        </div>

        {/* Caption */}
        {cur.caption && (
          <div className="absolute bottom-24 left-3 right-3 text-white text-center text-sm bg-black/40 rounded-lg p-2">
            {cur.caption}
          </div>
        )}

        {/* Tap zones */}
        {!pickerOpen && (
          <>
            <button onClick={prev} className="absolute left-0 top-12 w-1/3 h-[calc(100%-12rem)]" />
            <button onClick={next} className="absolute right-0 top-12 w-2/3 h-[calc(100%-12rem)]" />
          </>
        )}

        {/* Reactions bar (bottom) */}
        <div className="absolute bottom-3 left-3 right-3 z-20 flex items-end gap-2">
          {/* Viewers (author only) */}
          {author && (
            <button
              onClick={loadViewers}
              className="flex items-center gap-1 text-white text-sm bg-black/40 rounded-full px-3 py-1.5"
            >
              <Eye className="w-4 h-4" />
              {cur.views_count}
            </button>
          )}

          {/* Emoji reaction */}
          <div className="ml-auto relative">
            {pickerOpen && (
              <div className="absolute right-0 bottom-full mb-2 bg-surface border border-border rounded-full shadow-lg flex gap-1 px-2 py-1.5">
                <ReactionPicker current={myEmoji} inline onPick={onReact} />
              </div>
            )}
            <button
              onClick={() => {
                setPickerOpen((v) => {
                  const n = !v;
                  setPaused(n);
                  return n;
                });
              }}
              className="flex items-center gap-1 text-white text-sm bg-black/40 rounded-full px-3 py-1.5"
            >
              {myEmoji ? (
                <span className="text-base leading-none">{myEmoji}</span>
              ) : (
                <SmilePlus className="w-4 h-4" />
              )}
              {totalReactions > 0 && <span>{totalReactions}</span>}
            </button>
          </div>
        </div>
      </div>

      {showViewers && viewers && (
        <div
          className="absolute inset-0 bg-black/80 flex items-end z-50"
          onClick={() => {
            setShowViewers(false);
            setPaused(false);
          }}
        >
          <div
            className="w-full max-w-app mx-auto bg-surface rounded-t-2xl border-t border-border max-h-[70vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="text-center py-3 font-semibold border-b border-border">
              {viewers.length} viewers
            </div>
            {viewers.map((v) => (
              <div key={v.user.id} className="flex items-center gap-3 px-3 py-2">
                <Avatar src={v.user.avatar_url} name={v.user.username} size="sm" />
                <div className="text-sm font-semibold">{v.user.username}</div>
                <div className="text-xs text-muted ml-auto">{formatDate(v.viewed_at)}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
