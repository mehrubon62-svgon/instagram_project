import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { UserRow } from "@/components/shared/UserRow";
import { getFollowers, getFollowing } from "@/api/users";
import type { User } from "@/types";

interface Props {
  type: "followers" | "following";
}

export default function FollowsListPage({ type }: Props) {
  const { userId } = useParams<{ userId: string }>();
  const id = Number(userId);
  const nav = useNavigate();
  const [items, setItems] = useState<User[] | null>(null);

  useEffect(() => {
    const fn = type === "followers" ? getFollowers : getFollowing;
    fn(id).then((d) => setItems(d.items)).catch(() => setItems([]));
  }, [id, type]);

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base capitalize">{type}</h1>
      </header>
      <div>
        {items === null && (
          <div className="p-3 text-muted text-sm">Loading…</div>
        )}
        {items && items.length === 0 && (
          <div className="p-8 text-center text-muted">No users</div>
        )}
        {items?.map((u) => (
          <UserRow key={u.id} user={u} />
        ))}
      </div>
    </AppLayout>
  );
}
