import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as storiesApi from "@/api/stories";
import { Avatar } from "@/components/ui/Avatar";
import { Skeleton } from "@/components/ui/Skeleton";
import { Plus } from "lucide-react";
import type { StoryGroup } from "@/types";
import { useAuth } from "@/store/authStore";

export function StoriesBar() {
  const me = useAuth((s) => s.me);
  const [items, setItems] = useState<StoryGroup[] | null>(null);

  useEffect(() => {
    storiesApi.getFeed().then((d) => setItems(d.items)).catch(() => setItems([]));
  }, []);

  if (items === null) {
    return (
      <div className="flex gap-3 overflow-x-auto no-scrollbar py-2 px-3 border-b border-border">
        {Array.from({ length: 7 }).map((_, i) => (
          <Skeleton key={i} className="w-14 h-14 rounded-full" />
        ))}
      </div>
    );
  }

  return (
    <div className="flex gap-3 overflow-x-auto no-scrollbar py-2 px-3 border-b border-border">
      <Link to="/stories/create" className="flex flex-col items-center gap-1 shrink-0 active:scale-95 transition-transform duration-150">
        <div className="relative">
          <Avatar src={me?.avatar_url} name={me?.username} size="lg" />
          <div className="absolute -right-0.5 -bottom-0.5 w-5 h-5 rounded-full bg-accent flex items-center justify-center ring-2 ring-bg">
            <Plus className="w-3 h-3 text-white" />
          </div>
        </div>
        <span className="text-[11px] text-muted">Your story</span>
      </Link>

      {items.map((g) => (
        <Link
          to={`/stories/${g.user.id}`}
          key={g.user.id}
          className="flex flex-col items-center gap-1 shrink-0 w-16 active:scale-95 transition-transform duration-150"
        >
          <Avatar
            src={g.user.avatar_url}
            name={g.user.username}
            size="lg"
            ring
            unviewed={g.has_unviewed}
          />
          <span className="text-[11px] truncate w-16 text-center">{g.user.username}</span>
        </Link>
      ))}
    </div>
  );
}
