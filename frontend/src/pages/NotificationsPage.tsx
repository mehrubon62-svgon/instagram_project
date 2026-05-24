import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Skeleton } from "@/components/ui/Skeleton";
import { getNotifications, markAllRead } from "@/api/notifications";
import type { Notification } from "@/types";
import { formatDate } from "@/utils/format";
import { useWS } from "@/store/wsStore";

const TYPE_LABEL: Record<string, string> = {
  follow: "started following you",
  follow_request: "requested to follow you",
  like: "liked your post",
  comment: "commented on your post",
  mention: "mentioned you",
  tag: "tagged you in a photo",
  story_view: "viewed your story",
  reel_like: "liked your reel",
  message: "sent you a message",
};

export default function NotificationsPage() {
  const nav = useNavigate();
  const [items, setItems] = useState<Notification[] | null>(null);
  const resetUnread = useWS((s) => s.resetUnread);

  useEffect(() => {
    getNotifications().then((d) => setItems(d.items)).catch(() => setItems([]));
    markAllRead().then(() => resetUnread()).catch(() => {});
  }, [resetUnread]);

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Notifications</h1>
      </header>

      <div>
        {items === null && (
          <div className="space-y-2 p-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="flex gap-3 items-center">
                <Skeleton className="w-10 h-10 rounded-full" />
                <Skeleton className="h-4 flex-1" />
              </div>
            ))}
          </div>
        )}
        {items && items.length === 0 && (
          <div className="p-8 text-center text-muted">No notifications</div>
        )}
        {items?.map((n) => (
          <Link
            key={n.id}
            to={`/profile/${n.actor.id}`}
            className={`flex items-center gap-3 px-3 py-2 ${
              n.is_read ? "opacity-60" : ""
            }`}
          >
            <Avatar src={n.actor.avatar_url} name={n.actor.username} size="md" />
            <div className="flex-1 text-sm">
              <span className="font-semibold">{n.actor.username}</span>{" "}
              {TYPE_LABEL[n.type] || n.type}
              <div className="text-xs text-muted">{formatDate(n.created_at)}</div>
            </div>
          </Link>
        ))}
      </div>
    </AppLayout>
  );
}
