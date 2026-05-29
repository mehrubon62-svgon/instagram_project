import { useEffect, useState } from "react";
import { Heart, Pencil, Trash2 } from "lucide-react";
import { Avatar } from "@/components/ui/Avatar";
import type { Comment } from "@/types";
import { formatCount, formatDate } from "@/utils/format";
import {
  editComment,
  deleteCommentApi,
  likeCommentApi,
  getReplies,
} from "@/api/posts";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import { useAuth } from "@/store/authStore";

interface Props {
  comment: Comment;
  /** Parent username — shown as "→ @parent" */
  parentUsername?: string;
  onChange: (c: Comment) => void;
  onDelete: () => void;
  onReply: (c: Comment) => void;
  /** Depth in the tree (used for indentation) */
  depth?: number;
  /** A freshly inserted reply — show it at the top */
  injectedReply?: Comment | null;
  onReplyInjected?: () => void;
}

export function CommentItem({
  comment,
  parentUsername,
  onChange,
  onDelete,
  onReply,
  depth = 0,
  injectedReply,
  onReplyInjected,
}: Props) {
  const me = useAuth((s) => s.me);
  const isOwn = me?.id === comment.author.id;

  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(comment.text);
  const [liked, setLiked] = useState(comment.is_liked);
  const [likes, setLikes] = useState(comment.likes_count);
  const [busy, setBusy] = useState(false);

  // Replies
  const [replies, setReplies] = useState<Comment[]>([]);
  const [repliesOpen, setRepliesOpen] = useState(false);
  const [loadingReplies, setLoadingReplies] = useState(false);

  // If the parent injected a new reply — splice it into our thread
  useEffect(() => {
    if (!injectedReply) return;
    if (injectedReply.parent_id !== comment.id) return;
    setReplies((arr) => {
      if (arr.some((x) => x.id === injectedReply.id)) return arr;
      return [injectedReply, ...arr];
    });
    setRepliesOpen(true);
    onReplyInjected?.();
  }, [injectedReply, comment.id, onReplyInjected]);

  // Real count for the UI:
  const totalReplies = Math.max(comment.replies_count, replies.length);

  async function loadReplies() {
    if (loadingReplies) return;
    setLoadingReplies(true);
    try {
      const r = await getReplies(comment.id);
      setReplies(r.items);
      setRepliesOpen(true);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setLoadingReplies(false);
    }
  }

  async function onLike() {
    setLiked((v) => !v);
    setLikes((n) => n + (liked ? -1 : 1));
    try {
      const r = await likeCommentApi(comment.id);
      setLiked(r.is_liked);
      setLikes(r.likes_count);
    } catch (e) {
      setLiked(comment.is_liked);
      setLikes(comment.likes_count);
      toast(apiErrorMessage(e), "error");
    }
  }

  async function save() {
    if (!text.trim() || busy) return;
    setBusy(true);
    try {
      const c = await editComment(comment.id, text.trim());
      onChange(c);
      setEditing(false);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (busy) return;
    if (!confirm("Delete this comment?")) return;
    setBusy(true);
    try {
      await deleteCommentApi(comment.id);
      onDelete();
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ marginLeft: depth > 0 ? 28 : 0 }}>
      <div className="flex gap-3 py-2">
        <Avatar
          src={comment.author.avatar_url}
          name={comment.author.username}
          size={depth > 0 ? "xs" : "sm"}
        />
        <div className="flex-1 min-w-0">
          {parentUsername && (
            <div className="text-[11px] text-muted mb-0.5">
              <span className="text-accent">↳</span> Replying to{" "}
              <span className="text-accent">@{parentUsername}</span>
            </div>
          )}

          <div className="text-sm">
            <span className="font-semibold mr-1.5">{comment.author.username}</span>
            {editing ? (
              <span className="block mt-1 flex gap-2">
                <input
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  className="flex-1 h-8 px-2 rounded bg-card border border-border text-sm outline-none focus:border-accent"
                />
                <button
                  onClick={save}
                  disabled={busy || !text.trim()}
                  className="text-accent text-xs font-semibold disabled:text-muted"
                >
                  Save
                </button>
                <button
                  onClick={() => {
                    setText(comment.text);
                    setEditing(false);
                  }}
                  className="text-muted text-xs"
                >
                  Cancel
                </button>
              </span>
            ) : (
              <span>{comment.text}</span>
            )}
          </div>

          <div className="flex items-center gap-3 text-xs text-muted mt-0.5">
            <span>{formatDate(comment.created_at)}</span>
            {likes > 0 && <span>{formatCount(likes)} likes</span>}
            <button onClick={() => onReply(comment)} className="hover:text-text">
              Reply
            </button>
            {isOwn && !editing && (
              <>
                <button onClick={() => setEditing(true)} className="hover:text-text">
                  <Pencil className="w-3 h-3 inline" /> Edit
                </button>
                <button onClick={remove} className="hover:text-danger">
                  <Trash2 className="w-3 h-3 inline" /> Delete
                </button>
              </>
            )}
          </div>

          {/* Replies toggle (root comments only) */}
          {depth === 0 && totalReplies > 0 && (
            <button
              onClick={() => {
                if (repliesOpen) {
                  setRepliesOpen(false);
                } else if (replies.length > 0) {
                  setRepliesOpen(true);
                } else {
                  loadReplies();
                }
              }}
              className="text-xs text-muted mt-1.5 flex items-center gap-1.5"
            >
              <span className="block w-6 border-t border-border" />
              {repliesOpen
                ? "Hide replies"
                : `View ${totalReplies} ${totalReplies === 1 ? "reply" : "replies"}`}
              {loadingReplies && " …"}
            </button>
          )}
        </div>

        <button onClick={onLike} className="p-1 self-start">
          <Heart
            className={`w-3.5 h-3.5 ${liked ? "fill-danger text-danger" : "text-muted"}`}
          />
        </button>
      </div>

      {/* Nested replies */}
      {repliesOpen && replies.length > 0 && (
        <div>
          {replies.map((r) => (
            <CommentItem
              key={r.id}
              comment={r}
              parentUsername={comment.author.username}
              depth={1}
              onChange={(nc) =>
                setReplies((arr) => arr.map((x) => (x.id === nc.id ? nc : x)))
              }
              onDelete={() => setReplies((arr) => arr.filter((x) => x.id !== r.id))}
              onReply={(target) => onReply(target)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
