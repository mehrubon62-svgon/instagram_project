import { Link } from "react-router-dom";
import { Bookmark, Heart, MessageCircle, MoreHorizontal, Send, SmilePlus } from "lucide-react";
import { useEffect, useState } from "react";
import type { Post } from "@/types";
import { Avatar } from "@/components/ui/Avatar";
import { MediaSlider } from "@/components/ui/MediaSlider";
import { formatCount, formatDate } from "@/utils/format";
import { toggleLike, toggleSave } from "@/api/posts";
import { getPostReactions, reactToPost } from "@/api/reactions";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import { PostMenu } from "./PostMenu";
import { ShareSheet } from "./ShareSheet";
import { ReactionPicker } from "./ReactionPicker";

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

  const [myEmoji, setMyEmoji] = useState<string | null>(null);
  const [byEmoji, setByEmoji] = useState<Record<string, number>>({});
  const [pickerOpen, setPickerOpen] = useState(false);

  useEffect(() => {
    getPostReactions(post.id).then((r) => {
      setMyEmoji(r.my_emoji);
      setByEmoji(r.by_emoji);
    }).catch(() => {});
  }, [post.id]);

  async function onLike() {
    setLiked((v) => !v);
    setLikes((n) => n + (liked ? -1 : 1));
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

  async function onReact(emoji: string) {
    try {
      const r = await reactToPost(post.id, emoji);
      setMyEmoji(r.my_emoji);
      setByEmoji(r.by_emoji);
      setPickerOpen(false);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function onSave() {
    setSaved((v) => !v);
    try {
      const r = await toggleSave(post.id);
      setSaved(r.is_saved);
    } catch (e) {
      setSaved((v) => !v);
      toast(apiErrorMessage(e), "error");
    }
  }

  const totalReactions = Object.values(byEmoji).reduce((a, b) => a + b, 0);

  return (
    <article className="border-b border-border pb-3">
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
        <button onClick={() => setMenu(true)} className="p-1 text-muted">
          <MoreHorizontal className="w-5 h-5" />
        </button>
      </header>

      {post.is_repost && (
        <div className="px-3 pb-2 text-xs text-muted">↻ Reposted</div>
      )}

      <MediaSlider media={post.media} />

      <div className="flex items-center gap-1 px-3 pt-2">
        <button onClick={onLike} className="p-1 active:scale-90 transition-transform">
          <Heart className={`w-6 h-6 ${liked ? "fill-danger text-danger" : "text-text"}`} />
        </button>
        <Link to={`/posts/${post.id}`} className="p-1">
          <MessageCircle className="w-6 h-6" />
        </Link>
        <button
          onClick={() => setPickerOpen((v) => !v)}
          className="p-1 active:scale-90 transition-transform relative"
        >
          {myEmoji ? (
            <span className="text-xl leading-6">{myEmoji}</span>
          ) : (
            <SmilePlus className="w-6 h-6" />
          )}
          {pickerOpen && (
            <>
              <div className="fixed inset-0 z-40" onClick={() => setPickerOpen(false)} />
              <div className="absolute bottom-full mb-1 left-0 z-50 bg-surface border border-border rounded-full shadow-lg flex gap-1 px-2 py-1.5 animate-fade-up">
                <ReactionPicker
                  current={myEmoji}
                  inline
                  onPick={onReact}
                />
              </div>
            </>
          )}
        </button>
        <button
          onClick={() => setShareOpen(true)}
          className="p-1 active:scale-90 transition-transform"
          aria-label="Share"
        >
          <Send className="w-6 h-6" />
        </button>
        <button onClick={onSave} className="p-1 ml-auto active:scale-90 transition-transform">
          <Bookmark className={`w-6 h-6 ${saved ? "fill-text" : ""}`} />
        </button>
      </div>

      {!post.hide_likes && (
        <div className="px-3 pt-1 text-sm font-semibold">
          {formatCount(likes)} {likes === 1 ? "like" : "likes"}
        </div>
      )}

      {totalReactions > 0 && (
        <div className="px-3 pt-1 flex items-center gap-2 flex-wrap">
          {Object.entries(byEmoji).map(([e, c]) => (
            <button
              key={e}
              onClick={() => onReact(e)}
              className={`text-xs rounded-full px-2 py-0.5 border ${
                myEmoji === e ? "border-accent bg-accent/10" : "border-border bg-card"
              }`}
            >
              {e} {c}
            </button>
          ))}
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
