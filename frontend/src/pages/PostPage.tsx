import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, CornerUpLeft, Send, X } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { PostCard } from "@/components/shared/PostCard";
import { CommentItem } from "@/components/shared/CommentItem";
import { Skeleton } from "@/components/ui/Skeleton";
import { addComment, getComments, getPost } from "@/api/posts";
import type { Comment, Post } from "@/types";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function PostPage() {
  const { postId } = useParams<{ postId: string }>();
  const id = Number(postId);
  const nav = useNavigate();

  const [post, setPost] = useState<Post | null>(null);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [replyTo, setReplyTo] = useState<Comment | null>(null);
  const [injectedReply, setInjectedReply] = useState<Comment | null>(null);

  useEffect(() => {
    if (!id) return;
    getPost(id).then(setPost).catch((e) => toast(apiErrorMessage(e), "error"));
    getComments(id)
      .then((r) => setComments(r.items))
      .catch(() => setComments([]));
  }, [id]);

  async function send() {
    if (!text.trim() || sending) return;
    setSending(true);
    try {
      // If we're replying to a reply — use the root comment of the thread as the parent
      const rootParentId = findRootParent(replyTo);
      const c = await addComment(id, text.trim(), rootParentId ?? undefined);
      if (rootParentId) {
        // Inject into that root comment
        setInjectedReply(c);
      } else {
        setComments((prev) => [c, ...(prev || [])]);
      }
      setText("");
      setReplyTo(null);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setSending(false);
    }
  }

  // Lift parent_id to the root so all replies share the same depth
  function findRootParent(target: Comment | null): number | null {
    if (!target) return null;
    if (target.parent_id == null) return target.id;
    return target.parent_id;
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Post</h1>
      </header>

      {post ? (
        <PostCard post={post} onDeleted={() => nav(-1)} onChanged={(p) => setPost(p)} />
      ) : (
        <Skeleton className="aspect-square w-full" />
      )}

      <section className="px-3 pt-3 pb-28">
        {comments === null && (
          <div className="space-y-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <Skeleton key={i} className="h-10 w-full" />
            ))}
          </div>
        )}
        {comments && comments.length === 0 && (
          <div className="text-center text-muted py-6 text-sm">No comments yet</div>
        )}
        {comments?.map((c) => (
          <CommentItem
            key={c.id}
            comment={c}
            depth={0}
            injectedReply={injectedReply}
            onReplyInjected={() => setInjectedReply(null)}
            onChange={(nc) =>
              setComments((arr) => arr?.map((x) => (x.id === nc.id ? nc : x)) || null)
            }
            onDelete={() =>
              setComments((arr) => arr?.filter((x) => x.id !== c.id) || null)
            }
            onReply={(target) => setReplyTo(target)}
          />
        ))}
      </section>

      {replyTo && (
        <div className="fixed bottom-12 left-1/2 -translate-x-1/2 w-full max-w-app bg-bg border-t border-border px-3 py-2 flex items-center gap-2">
          <CornerUpLeft className="w-4 h-4 text-accent" />
          <div className="flex-1 min-w-0">
            <div className="text-xs text-accent">
              Replying to {replyTo.author.username}
            </div>
            <div className="text-xs text-muted truncate">{replyTo.text}</div>
          </div>
          <button onClick={() => setReplyTo(null)} className="p-1">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      <div className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-app bg-bg border-t border-border p-2 flex gap-2 items-center">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") send();
          }}
          placeholder={
            replyTo ? `Reply to @${replyTo.author.username}…` : "Add a comment…"
          }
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
    </AppLayout>
  );
}
