import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Search, Star, Plus, X } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Skeleton } from "@/components/ui/Skeleton";
import { addCloseFriend, getCloseFriends, removeCloseFriend } from "@/api/closeFriends";
import { searchUsers } from "@/api/users";
import { useDebounce } from "@/hooks/useDebounce";
import type { User } from "@/types";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function CloseFriendsPage() {
  const nav = useNavigate();
  const [list, setList] = useState<User[] | null>(null);
  const [q, setQ] = useState("");
  const dq = useDebounce(q, 300);
  const [search, setSearch] = useState<User[]>([]);

  useEffect(() => {
    getCloseFriends().then(setList).catch(() => setList([]));
  }, []);

  useEffect(() => {
    if (!dq.trim()) {
      setSearch([]);
      return;
    }
    searchUsers(dq).then(setSearch).catch(() => setSearch([]));
  }, [dq]);

  async function add(u: User) {
    try {
      await addCloseFriend(u.id);
      setList((arr) => (arr ? [u, ...arr.filter((x) => x.id !== u.id)] : [u]));
      toast(`Added ${u.username}`, "success");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function remove(u: User) {
    try {
      await removeCloseFriend(u.id);
      setList((arr) => arr?.filter((x) => x.id !== u.id) || null);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  const isAdded = (id: number) => list?.some((u) => u.id === id);

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base flex items-center gap-1">
          <Star className="w-4 h-4 text-accent" />
          Close Friends
        </h1>
      </header>

      <div className="p-3 border-b border-border">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search to add"
            className="w-full h-10 pl-9 pr-3 rounded-lg bg-card border border-border outline-none text-sm"
          />
        </div>
      </div>

      {q.trim() ? (
        <div>
          {search.length === 0 ? (
            <div className="p-6 text-center text-muted text-sm">No users found</div>
          ) : (
            search.map((u) => (
              <div key={u.id} className="flex items-center gap-3 px-3 py-2">
                <Avatar src={u.avatar_url} name={u.username} size="md" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-semibold truncate">{u.username}</div>
                  {u.full_name && <div className="text-xs text-muted truncate">{u.full_name}</div>}
                </div>
                {isAdded(u.id) ? (
                  <button onClick={() => remove(u)} className="p-1.5 text-muted">
                    <X className="w-5 h-5" />
                  </button>
                ) : (
                  <button onClick={() => add(u)} className="p-1.5 text-accent">
                    <Plus className="w-5 h-5" />
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      ) : list === null ? (
        <div className="p-3 space-y-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-12" />
          ))}
        </div>
      ) : list.length === 0 ? (
        <div className="p-8 text-center text-muted text-sm">No close friends yet</div>
      ) : (
        list.map((u) => (
          <div key={u.id} className="flex items-center gap-3 px-3 py-2">
            <Avatar src={u.avatar_url} name={u.username} size="md" />
            <div className="flex-1 min-w-0">
              <div className="text-sm font-semibold truncate">{u.username}</div>
              {u.full_name && <div className="text-xs text-muted truncate">{u.full_name}</div>}
            </div>
            <button onClick={() => remove(u)} className="p-1.5 text-muted">
              <X className="w-5 h-5" />
            </button>
          </div>
        ))
      )}
    </AppLayout>
  );
}
