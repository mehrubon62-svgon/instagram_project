import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Send } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { PostCard } from "@/components/shared/PostCard";
import { Avatar } from "@/components/ui/Avatar";
import { Skeleton } from "@/components/ui/Skeleton";
import { addComment, getComments, getPost } from "@/api/posts";
import { formatDate } from "@/utils/format";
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

  useEffect(() => {
    if (!id) return;
    getPost(id).then(setPost).catch((e) => toast(apiErrorMessage(e), "error"));
    getComments(id).then((r) => setComments(r.items)).catch(() => setComments([]));
  }, [id]);

  async function send() {
    if (!text.trim() || sending) return;
    setSending(true);
    try {
      const c = await addComment(id, text.trim());
      setComments((prev) => [c, ...(prev || [])]);
      setText("");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setSending(false);
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Post</h1>
      </header>

      {post ? <PostCard post={post} /> : <Skeleton className="aspect-square w-full" />}

      <section className="px-3 pt-3 pb-24">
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
          <div key={c.id} className="flex gap-3 py-2">
            <Avatar src={c.author.avatar_url} name={c.author.username} size="sm" />
            <div className="flex-1 min-w-0">
              <div className="text-sm">
                <span className="font-semibold mr-1.5">{c.author.username}</span>
                {c.text}
              </div>
              <div className="text-xs text-muted mt-0.5">
                {formatDate(c.created_at)} • {c.likes_count} likes
              </div>
            </div>
          </div>
        ))}
      </section>

      <div className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-app bg-bg border-t border-border p-2 flex gap-2 items-center">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") send();
          }}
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
    </AppLayout>
  );
}
