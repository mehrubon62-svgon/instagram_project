import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Check, Search, Users } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Input } from "@/components/ui/Input";
import { Skeleton } from "@/components/ui/Skeleton";
import { getMutualFollowers } from "@/api/follows";
import { createGroup } from "@/api/chats";
import type { User } from "@/types";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function CreateGroupPage() {
  const nav = useNavigate();
  const [name, setName] = useState("");
  const [q, setQ] = useState("");
  const [contacts, setContacts] = useState<User[] | null>(null);
  const [selected, setSelected] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    getMutualFollowers()
      .then((r) => setContacts(r.items))
      .catch(() => setContacts([]));
  }, []);

  function toggle(u: User) {
    setSelected((arr) =>
      arr.some((x) => x.id === u.id) ? arr.filter((x) => x.id !== u.id) : [...arr, u]
    );
  }

  // Local filtering by search string
  const filtered = useMemo(() => {
    if (!contacts) return [];
    const term = q.trim().toLowerCase();
    if (!term) return contacts;
    return contacts.filter(
      (u) =>
        u.username.toLowerCase().includes(term) ||
        (u.full_name || "").toLowerCase().includes(term)
    );
  }, [contacts, q]);

  async function create() {
    if (!name.trim() || selected.length === 0) return;
    setLoading(true);
    try {
      const c = await createGroup(name.trim(), selected.map((u) => u.id));
      toast("Group created", "success");
      nav(`/chats/${c.id}`);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">New Group</h1>
        <button
          onClick={create}
          disabled={loading || !name.trim() || selected.length === 0}
          className="ml-auto text-accent text-sm font-semibold disabled:text-muted"
        >
          {loading ? "Creating…" : "Create"}
        </button>
      </header>

      <div className="p-3 space-y-3">
        <Input
          placeholder="Group name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
          <input
            placeholder="Search mutuals"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            className="w-full h-11 pl-9 pr-3 rounded-lg bg-card border border-border focus:border-accent outline-none text-sm"
          />
        </div>
      </div>

      {selected.length > 0 && (
        <div className="px-3 pb-2 flex gap-2 overflow-x-auto no-scrollbar">
          {selected.map((u) => (
            <button
              key={u.id}
              onClick={() => toggle(u)}
              className="flex flex-col items-center w-14 shrink-0"
            >
              <Avatar src={u.avatar_url} name={u.username} size="md" />
              <div className="text-[11px] truncate w-14 text-center">{u.username}</div>
            </button>
          ))}
        </div>
      )}

      <div className="border-t border-border">
        <div className="px-3 py-2 text-xs uppercase text-muted flex items-center gap-1">
          <Users className="w-3.5 h-3.5" />
          Mutual followers
        </div>

        {contacts === null && (
          <div className="p-3 space-y-2">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-12" />
            ))}
          </div>
        )}

        {contacts && filtered.length === 0 ? (
          <div className="p-6 text-center text-muted text-sm">
            {q.trim()
              ? "No matches"
              : "You can chat in groups with mutual followers only. Follow people back to see them here."}
          </div>
        ) : (
          filtered.map((u) => {
            const sel = selected.some((x) => x.id === u.id);
            return (
              <button
                key={u.id}
                onClick={() => toggle(u)}
                className="w-full flex items-center gap-3 px-3 py-2 active:bg-card text-left"
              >
                <Avatar src={u.avatar_url} name={u.username} size="md" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-semibold truncate">{u.username}</div>
                  {u.full_name && (
                    <div className="text-xs text-muted truncate">{u.full_name}</div>
                  )}
                </div>
                <div
                  className={`w-6 h-6 rounded-full border ${
                    sel ? "bg-accent border-accent" : "border-border"
                  } flex items-center justify-center`}
                >
                  {sel && <Check className="w-4 h-4 text-white" />}
                </div>
              </button>
            );
          })
        )}
      </div>
    </AppLayout>
  );
}
