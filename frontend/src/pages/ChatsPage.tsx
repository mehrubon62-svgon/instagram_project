import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Users, Plus } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Skeleton } from "@/components/ui/Skeleton";
import { getChats } from "@/api/chats";
import type { Chat } from "@/types";
import { formatDate } from "@/utils/format";
import { useWS } from "@/store/wsStore";

export default function ChatsPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<Chat[] | null>(null);
  const subscribe = useWS((s) => s.subscribe);

  useEffect(() => {
    getChats().then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  // live updates: when new message arrives, refetch chat list
  useEffect(() => {
    return subscribe((event) => {
      if (event === "message:new" || event === "chat:updated") {
        getChats().then((d) => setItems(d.items)).catch(() => {});
      }
    });
  }, [subscribe]);

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Chats</h1>
        <Link to="/chats/new-group" className="ml-auto p-1">
          <Plus className="w-5 h-5" />
        </Link>
      </header>

      <div>
        {items === null && (
          <div className="space-y-2 p-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="flex gap-3 items-center">
                <Skeleton className="w-12 h-12 rounded-full" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-3 w-1/3" />
                  <Skeleton className="h-3 w-2/3" />
                </div>
              </div>
            ))}
          </div>
        )}
        {items && items.length === 0 && (
          <div className="p-8 text-center text-muted">No chats yet</div>
        )}
        {items?.map((c) => {
          const title =
            c.type === "group"
              ? c.name || "Group"
              : c.peer?.username || "Chat";
          const lastText =
            c.last_message?.text ||
            (c.last_message?.content_type === "image"
              ? "📷 Photo"
              : c.last_message?.content_type === "video"
              ? "🎬 Video"
              : c.last_message?.content_type === "voice"
              ? "🎙 Voice"
              : c.last_message?.content_type === "file"
              ? "📎 File"
              : c.last_message?.content_type === "post"
              ? "🖼 Shared a post"
              : c.last_message?.content_type === "reel"
              ? "▶ Shared a reel"
              : "");
          return (
            <Link
              key={c.id}
              to={`/chats/${c.id}`}
              className="flex items-center gap-3 px-3 py-2 active:bg-card"
            >
              {c.type === "group" ? (
                <div className="w-12 h-12 rounded-full bg-card flex items-center justify-center">
                  <Users className="w-5 h-5 text-muted" />
                </div>
              ) : (
                <Avatar src={c.peer?.avatar_url} name={c.peer?.username} size="lg" />
              )}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1">
                  <span className="text-sm font-semibold truncate">{title}</span>
                  {c.peer?.is_verified && <span className="text-accent text-xs">✓</span>}
                </div>
                <div className="text-xs text-muted truncate">
                  {lastText || "No messages yet"}
                </div>
              </div>
              <div className="flex flex-col items-end gap-1">
                <span className="text-[11px] text-muted">
                  {c.last_message ? formatDate(c.last_message.created_at) : ""}
                </span>
                {c.unread_count > 0 && (
                  <span className="bg-accent text-white text-[10px] min-w-5 h-5 px-1.5 rounded-full flex items-center justify-center">
                    {c.unread_count}
                  </span>
                )}
              </div>
            </Link>
          );
        })}
      </div>
    </AppLayout>
  );
}
