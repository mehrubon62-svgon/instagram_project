import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Heart,
  MessageCircle,
  Send,
  Pause,
  Play,
  ArrowLeft,
  Volume2,
  VolumeX,
  SmilePlus,
  Plus,
} from "lucide-react";
import { addReelComment, getReelComments, getReels, likeReel, viewReel } from "@/api/reels";
import { getReelReactions, reactToReel } from "@/api/reactions";
import type { Reel, Comment } from "@/types";
import { Avatar } from "@/components/ui/Avatar";
import { BottomSheet } from "@/components/ui/BottomSheet";
import { ShareSheet } from "@/components/shared/ShareSheet";
import { ReactionPicker } from "@/components/shared/ReactionPicker";
import { formatCount, formatDate, getMediaUrl } from "@/utils/format";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function ReelsPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<Reel[] | null>(null);
  const [muted, setMuted] = useState(true);
  const containerRef = useRef<HTMLDivElement>(null);
  const viewedRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    getReels(0, 20).then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  useEffect(() => {
    if (!items || items.length === 0 || !containerRef.current) return;
    const cards = containerRef.current.querySelectorAll<HTMLDivElement>("[data-reel-id]");
    if (!cards.length) return;
    const obs = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          const card = e.target as HTMLDivElement;
          const v = card.querySelector("video") as HTMLVideoElement | null;
          if (!v) continue;
          const id = Number(card.dataset.reelId);
          if (e.isIntersecting && e.intersectionRatio >= 0.6) {
            v.play().catch(() => {});
            if (!viewedRef.current.has(id)) {
              viewedRef.current.add(id);
              viewReel(id).catch(() => {});
            }
          } else {
            v.pause();
            v.currentTime = 0;
          }
        }
      },
      { root: containerRef.current, threshold: [0.0, 0.6, 1.0] }
    );
    cards.forEach((c) => obs.observe(c));
    return () => obs.disconnect();
  }, [items]);

  if (items === null)
    return (
      <div className="fixed inset-0 z-30 flex justify-center bg-black">
        <div className="w-full max-w-app flex items-center justify-center text-white">
          Loading reels…
        </div>
      </div>
    );

  if (items.length === 0)
    return (
      <div className="fixed inset-0 z-30 flex justify-center bg-black">
        <div className="w-full max-w-app flex flex-col items-center justify-center text-white gap-4">
          <div>No reels yet</div>
          <button onClick={() => nav("/feed")} className="text-accent text-sm">
            Back to feed
          </button>
        </div>
      </div>
    );

  return (
    <div className="fixed inset-0 z-30 flex justify-center bg-black">
      <div className="relative w-full max-w-app h-full bg-black overflow-hidden">
        <div className="absolute top-0 left-0 right-0 z-20 flex items-center px-3 pt-3 pb-2 bg-gradient-to-b from-black/60 to-transparent">
          <button onClick={() => nav("/feed")} className="p-1 text-white">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <span className="ml-2 text-white font-semibold">Reels</span>
          <Link
            to="/reels/create"
            className="ml-auto p-2 text-white rounded-full bg-white/10"
            aria-label="Create reel"
          >
            <Plus className="w-4 h-4" />
          </Link>
          <button
            onClick={() => setMuted((m) => !m)}
            className="ml-2 p-2 text-white rounded-full bg-white/10"
          >
            {muted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>
        </div>

        <div
          ref={containerRef}
          className="absolute inset-0 overflow-y-auto snap-y snap-mandatory"
          style={{ scrollSnapType: "y mandatory" }}
        >
          {items.map((r) => (
            <ReelItem key={r.id} reel={r} muted={muted} />
          ))}
        </div>
      </div>
    </div>
  );
}

function ReelItem({ reel, muted }: { reel: Reel; muted: boolean }) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [paused, setPaused] = useState(false);
  const [liked, setLiked] = useState(reel.is_liked);
  const [likes, setLikes] = useState(reel.likes_count);
  const [progress, setProgress] = useState(0);

  const [likePulseKey, setLikePulseKey] = useState(0);
  const [doubleTapKey, setDoubleTapKey] = useState(0);
  const lastTapRef = useRef<number>(0);

  // Reactions state
  const [myEmoji, setMyEmoji] = useState<string | null>(null);
  const [byEmoji, setByEmoji] = useState<Record<string, number>>({});
  const [pickerOpen, setPickerOpen] = useState(false);

  // Sheets
  const [commentsOpen, setCommentsOpen] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);

  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    v.muted = muted;
  }, [muted]);

  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    const onTime = () => {
      if (v.duration) setProgress((v.currentTime / v.duration) * 100);
    };
    v.addEventListener("timeupdate", onTime);
    return () => v.removeEventListener("timeupdate", onTime);
  }, []);

  useEffect(() => {
    getReelReactions(reel.id).then((r) => {
      setMyEmoji(r.my_emoji);
      setByEmoji(r.by_emoji);
    }).catch(() => {});
  }, [reel.id]);

  function togglePlay() {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) {
      v.play().catch(() => {});
      setPaused(false);
    } else {
      v.pause();
      setPaused(true);
    }
  }

  function onVideoTap() {
    const now = Date.now();
    if (now - lastTapRef.current < 280) {
      // double-tap → like
      setDoubleTapKey((k) => k + 1);
      if (!liked) onLike();
      lastTapRef.current = 0;
    } else {
      lastTapRef.current = now;
      togglePlay();
    }
  }

  async function onLike() {
    setLiked((x) => !x);
    setLikes((n) => n + (liked ? -1 : 1));
    setLikePulseKey((k) => k + 1);
    try {
      const r = await likeReel(reel.id);
      setLiked(r.is_liked);
      setLikes(r.likes_count);
    } catch {
      setLiked(reel.is_liked);
      setLikes(reel.likes_count);
    }
  }

  async function onReact(emoji: string) {
    try {
      const r = await reactToReel(reel.id, emoji);
      setMyEmoji(r.my_emoji);
      setByEmoji(r.by_emoji);
      setPickerOpen(false);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  return (
    <div
      data-reel-id={reel.id}
      className="snap-start relative w-full bg-black overflow-hidden"
      style={{ height: "100dvh", scrollSnapAlign: "start", scrollSnapStop: "always" }}
    >
      <video
        ref={videoRef}
        src={getMediaUrl(reel.video_url)}
        poster={reel.cover_url ? getMediaUrl(reel.cover_url) : undefined}
        loop
        muted={muted}
        playsInline
        preload="metadata"
        controls={false}
        onClick={onVideoTap}
        className="absolute inset-0 w-full h-full object-cover"
      />

      {/* Double-tap heart */}
      {doubleTapKey > 0 && (
        <Heart
          key={doubleTapKey}
          className="pointer-events-none absolute top-1/2 left-1/2 w-28 h-28 fill-danger text-danger drop-shadow-2xl animate-double-tap"
        />
      )}

      {paused && (
        <button onClick={togglePlay} className="absolute inset-0 flex items-center justify-center">
          <div className="bg-black/40 rounded-full p-4">
            <Play className="w-10 h-10 text-white" />
          </div>
        </button>
      )}

      <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-white/20">
        <div className="h-full bg-white" style={{ width: `${progress}%` }} />
      </div>

      <div className="absolute right-2 bottom-24 flex flex-col gap-4 items-center text-white">
        <button onClick={onLike} className="flex flex-col items-center active:scale-90 transition-transform duration-150">
          <Heart
            key={`like-${likePulseKey}`}
            className={`w-7 h-7 transition-colors ${
              liked ? "fill-danger text-danger animate-like-pop" : ""
            }`}
          />
          <span className="text-xs">{formatCount(likes)}</span>
        </button>
        <button
          onClick={() => setCommentsOpen(true)}
          className="flex flex-col items-center active:scale-90 transition-transform"
        >
          <MessageCircle className="w-7 h-7" />
          <span className="text-xs">{formatCount(reel.comments_count)}</span>
        </button>

        <div className="relative flex flex-col items-center">
          <button
            onClick={() => setPickerOpen((v) => !v)}
            className="active:scale-90 transition-transform"
          >
            {myEmoji ? (
              <span className="text-2xl leading-7">{myEmoji}</span>
            ) : (
              <SmilePlus className="w-7 h-7" />
            )}
          </button>
          {Object.keys(byEmoji).length > 0 && (
            <span className="text-xs">
              {Object.values(byEmoji).reduce((a, b) => a + b, 0)}
            </span>
          )}
          {pickerOpen && (
            <>
              <div className="fixed inset-0 z-40" onClick={() => setPickerOpen(false)} />
              <div className="absolute right-0 bottom-full mb-2 z-50 bg-surface border border-border rounded-full shadow-lg flex gap-1 px-2 py-1.5">
                <ReactionPicker current={myEmoji} inline onPick={onReact} />
              </div>
            </>
          )}
        </div>

        <button
          onClick={() => setShareOpen(true)}
          className="flex flex-col items-center active:scale-90 transition-transform"
        >
          <Send className="w-7 h-7" />
        </button>
        <button onClick={togglePlay} className="flex flex-col items-center">
          {paused ? <Play className="w-6 h-6" /> : <Pause className="w-6 h-6" />}
        </button>
      </div>

      <div className="absolute left-3 right-16 bottom-6 text-white">
        <Link to={`/profile/${reel.user.id}`} className="flex items-center gap-2 mb-1">
          <Avatar src={reel.user.avatar_url} name={reel.user.username} size="sm" />
          <span className="font-semibold text-sm">{reel.user.username}</span>
          {reel.user.is_verified && <span className="text-accent text-xs">✓</span>}
        </Link>
        {reel.caption && <div className="text-sm line-clamp-2">{reel.caption}</div>}
        {reel.audio && (
          <div className="text-xs mt-1 opacity-80 truncate">
            ♪ {reel.audio.title}
            {reel.audio.artist ? ` — ${reel.audio.artist}` : ""}
          </div>
        )}
      </div>

      <ReelCommentsSheet
        reelId={reel.id}
        open={commentsOpen}
        onClose={() => setCommentsOpen(false)}
      />
      <ShareSheet open={shareOpen} onClose={() => setShareOpen(false)} reelId={reel.id} />
    </div>
  );
}

function ReelCommentsSheet({
  reelId,
  open,
  onClose,
}: {
  reelId: number;
  open: boolean;
  onClose: () => void;
}) {
  const [items, setItems] = useState<Comment[] | null>(null);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (!open) return;
    setItems(null);
    getReelComments(reelId).then((d) => setItems(d.items)).catch(() => setItems([]));
  }, [open, reelId]);

  async function send() {
    if (!text.trim() || sending) return;
    setSending(true);
    try {
      const c = await addReelComment(reelId, text.trim());
      setItems((prev) => [c, ...(prev || [])]);
      setText("");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setSending(false);
    }
  }

  return (
    <BottomSheet open={open} onClose={onClose} title="Comments">
      <div className="max-h-[60vh] overflow-y-auto px-3 py-2">
        {items === null && <div className="text-muted text-sm py-4">Loading…</div>}
        {items && items.length === 0 && (
          <div className="text-muted text-sm text-center py-6">No comments yet</div>
        )}
        {items?.map((c) => (
          <div key={c.id} className="flex gap-3 py-2">
            <Avatar src={c.author.avatar_url} name={c.author.username} size="sm" />
            <div className="flex-1 min-w-0">
              <div className="text-sm">
                <span className="font-semibold mr-1.5">{c.author.username}</span>
                {c.text}
              </div>
              <div className="text-xs text-muted mt-0.5">{formatDate(c.created_at)}</div>
            </div>
          </div>
        ))}
      </div>
      <div className="border-t border-border p-2 flex gap-2 items-center">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Add a comment…"
          className="flex-1 h-10 px-3 rounded-lg bg-card border border-border outline-none text-sm"
        />
        <button
          onClick={send}
          disabled={!text.trim() || sending}
          className="h-10 px-3 text-accent disabled:text-muted"
        >
          <Send className="w-5 h-5" />
        </button>
      </div>
    </BottomSheet>
  );
}
