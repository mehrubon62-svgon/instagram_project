import { Link } from "react-router-dom";
import { Bookmark, Heart, MessageCircle, MoreHorizontal, Send } from "lucide-react";
import { useRef, useState } from "react";
import type { Post } from "@/types";
import { Avatar } from "@/components/ui/Avatar";
import { MediaSlider } from "@/components/ui/MediaSlider";
import { formatCount, formatDate } from "@/utils/format";
import { toggleLike, toggleSave } from "@/api/posts";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import { PostMenu } from "./PostMenu";
import { ShareSheet } from "./ShareSheet";

interface Props {
  post: Post;
  onChanged?: (p: Post) => void;
  onDeleted?: () => void;
}

function renderCaption(text: string | null) {
  if (!text) return null;
  const parts = text.split(/(\s+)/);
  return parts.map((p, i) => {
    if (p.startsWith("#")) {
      const tag = p.slice(1);
      return (
        <Link key={i} to={`/hashtags/${tag}`} className="text-accent">
          {p}
        </Link>
      );
    }
    if (p.startsWith("@")) {
      const u = p.slice(1);
      return (
        <Link key={i} to={`/u/${u}`} className="text-accent">
          {p}
        </Link>
      );
    }
    return <span key={i}>{p}</span>;
  });
}

export function PostCard({ post, onChanged, onDeleted }: Props) {
  const [liked, setLiked] = useState(post.is_liked);
  const [likes, setLikes] = useState(post.likes_count);
  const [saved, setSaved] = useState(false);
  const [menu, setMenu] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);

  // animations
  const [likePulseKey, setLikePulseKey] = useState(0);
  const [savePulseKey, setSavePulseKey] = useState(0);
  const [doubleTapKey, setDoubleTapKey] = useState(0);
  const lastTapRef = useRef<number>(0);

  async function doLike(forceLike?: boolean) {
    const newLiked = forceLike ?? !liked;
    if (newLiked === liked && forceLike === undefined) return;
    setLiked(newLiked);
    setLikes((n) => n + (newLiked ? 1 : -1));
    setLikePulseKey((k) => k + 1);
    try {
      const r = await toggleLike(post.id);
      setLiked(r.is_liked);
      setLikes(r.likes_count);
    } catch (e) {
      setLiked(post.is_liked);
      setLikes(post.likes_count);
      toast(apiErrorMessage(e), "error");
    }
  }

  function onMediaTap() {
    const now = Date.now();
    if (now - lastTapRef.current < 280) {
      // double-tap
      setDoubleTapKey((k) => k + 1);
      if (!liked) doLike(true);
      else {
        // already liked — just play the animation, don't unlike
        setDoubleTapKey((k) => k + 1);
      }
      lastTapRef.current = 0;
    } else {
      lastTapRef.current = now;
    }
  }

  async function onSave() {
    setSaved((v) => !v);
    setSavePulseKey((k) => k + 1);
    try {
      const r = await toggleSave(post.id);
      setSaved(r.is_saved);
    } catch (e) {
      setSaved((v) => !v);
      toast(apiErrorMessage(e), "error");
    }
  }

  return (
    <article className="border-b border-border pb-3 page-fade">
      <header className="flex items-center gap-3 px-3 py-2.5">
        <Link to={`/profile/${post.author.id}`}>
          <Avatar src={post.author.avatar_url} name={post.author.username} size="sm" />
        </Link>
        <Link to={`/profile/${post.author.id}`} className="flex-1">
          <div className="flex items-center gap-1">
            <span className="text-sm font-semibold">{post.author.username}</span>
            {post.author.is_verified && <span className="text-accent text-xs">✓</span>}
            <span className="text-muted text-xs ml-1">• {formatDate(post.created_at)}</span>
          </div>
          {post.location && <div className="text-[11px] text-muted">{post.location}</div>}
        </Link>
        <button
          onClick={() => setMenu(true)}
          className="p-1 text-muted active:scale-90 transition-transform duration-150"
        >
          <MoreHorizontal className="w-5 h-5" />
        </button>
      </header>

      {post.is_repost && (
        <div className="px-3 pb-2 text-xs text-muted">↻ Reposted</div>
      )}

      <div onClick={onMediaTap} className="relative select-none">
        <MediaSlider media={post.media} />
        {/* Heart double-tap overlay */}
        {doubleTapKey > 0 && (
          <Heart
            key={doubleTapKey}
            className="pointer-events-none absolute top-1/2 left-1/2 w-24 h-24 fill-danger text-danger drop-shadow-lg animate-double-tap"
          />
        )}
      </div>

      <div className="flex items-center gap-1 px-3 pt-2">
        <button
          onClick={() => doLike()}
          className="p-1 active:scale-90 transition-transform duration-150"
        >
          <Heart
            key={`like-${likePulseKey}`}
            className={`w-6 h-6 transition-colors ${
              liked ? "fill-danger text-danger animate-like-pop" : "text-text"
            }`}
          />
        </button>
        <Link to={`/posts/${post.id}`} className="p-1 active:scale-90 transition-transform duration-150">
          <MessageCircle className="w-6 h-6" />
        </Link>
        <button
          onClick={() => setShareOpen(true)}
          className="p-1 active:scale-90 transition-transform duration-150"
          aria-label="Share"
        >
          <Send className="w-6 h-6" />
        </button>
        <button
          onClick={onSave}
          className="p-1 ml-auto active:scale-90 transition-transform duration-150"
        >
          <Bookmark
            key={`save-${savePulseKey}`}
            className={`w-6 h-6 transition-colors ${
              saved ? "fill-text animate-bump" : ""
            }`}
          />
        </button>
      </div>

      {!post.hide_likes && (
        <div className="px-3 pt-1 text-sm font-semibold">
          {formatCount(likes)} {likes === 1 ? "like" : "likes"}
        </div>
      )}

      {post.caption && (
        <div className="px-3 pt-1 text-sm">
          <Link to={`/profile/${post.author.id}`} className="font-semibold mr-2">
            {post.author.username}
          </Link>
          <span className="text-text">{renderCaption(post.caption)}</span>
        </div>
      )}

      {post.comments_count > 0 && (
        <Link to={`/posts/${post.id}`} className="px-3 pt-1 text-sm text-muted block">
          View all {post.comments_count} {post.comments_count === 1 ? "comment" : "comments"}
        </Link>
      )}

      <PostMenu
        open={menu}
        onClose={() => setMenu(false)}
        post={post}
        onPostChanged={onChanged}
        onPostDeleted={onDeleted}
      />
      <ShareSheet open={shareOpen} onClose={() => setShareOpen(false)} postId={post.id} />
    </article>
  );
}
