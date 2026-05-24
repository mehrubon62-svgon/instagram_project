import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Heart, MessageCircle, Send, Pause, Play, ArrowLeft, Volume2, VolumeX } from "lucide-react";
import { getReels, likeReel, viewReel } from "@/api/reels";
import type { Reel } from "@/types";
import { Avatar } from "@/components/ui/Avatar";
import { formatCount, getMediaUrl } from "@/utils/format";

export default function ReelsPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<Reel[] | null>(null);
  const [muted, setMuted] = useState(true);
  const containerRef = useRef<HTMLDivElement>(null);
  const viewedRef = useRef<Set<number>>(new Set());

  useEffect(() => {
    getReels(0, 20).then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  // Управление воспроизведением через IntersectionObserver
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
            // Активный — играем
            v.play().catch(() => {
              // Если autoplay запрещён, оставим паузу. Пользователь нажмёт.
            });
            // count view один раз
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
      {
        root: containerRef.current,
        threshold: [0.0, 0.6, 1.0],
      }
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
        {/* Header overlay */}
        <div className="absolute top-0 left-0 right-0 z-20 flex items-center px-3 pt-3 pb-2 bg-gradient-to-b from-black/60 to-transparent">
          <button onClick={() => nav("/feed")} className="p-1 text-white">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <span className="ml-2 text-white font-semibold">Reels</span>
          <button
            onClick={() => setMuted((m) => !m)}
            className="ml-auto p-2 text-white rounded-full bg-white/10"
            aria-label={muted ? "Unmute" : "Mute"}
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

  async function onLike() {
    setLiked((x) => !x);
    setLikes((n) => n + (liked ? -1 : 1));
    try {
      const r = await likeReel(reel.id);
      setLiked(r.is_liked);
      setLikes(r.likes_count);
    } catch {
      setLiked(reel.is_liked);
      setLikes(reel.likes_count);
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
        onClick={togglePlay}
        className="absolute inset-0 w-full h-full object-cover"
      />

      {/* Play overlay при паузе */}
      {paused && (
        <button
          onClick={togglePlay}
          className="absolute inset-0 flex items-center justify-center"
        >
          <div className="bg-black/40 rounded-full p-4">
            <Play className="w-10 h-10 text-white" />
          </div>
        </button>
      )}

      {/* Прогресс */}
      <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-white/20">
        <div className="h-full bg-white" style={{ width: `${progress}%` }} />
      </div>

      {/* Right actions */}
      <div className="absolute right-2 bottom-24 flex flex-col gap-4 items-center text-white">
        <button onClick={onLike} className="flex flex-col items-center active:scale-90 transition-transform">
          <Heart className={`w-7 h-7 ${liked ? "fill-danger text-danger" : ""}`} />
          <span className="text-xs">{formatCount(likes)}</span>
        </button>
        <button className="flex flex-col items-center">
          <MessageCircle className="w-7 h-7" />
          <span className="text-xs">{formatCount(reel.comments_count)}</span>
        </button>
        <button className="flex flex-col items-center">
          <Send className="w-7 h-7" />
        </button>
        <button onClick={togglePlay} className="flex flex-col items-center">
          {paused ? <Play className="w-6 h-6" /> : <Pause className="w-6 h-6" />}
        </button>
      </div>

      {/* Bottom info */}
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
    </div>
  );
}
