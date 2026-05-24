import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Check } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { searchUsers } from "@/api/users";
import { createGroup } from "@/api/chats";
import { useDebounce } from "@/hooks/useDebounce";
import type { User } from "@/types";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function CreateGroupPage() {
  const nav = useNavigate();
  const [name, setName] = useState("");
  const [q, setQ] = useState("");
  const dq = useDebounce(q, 300);
  const [results, setResults] = useState<User[]>([]);
  const [selected, setSelected] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!dq.trim()) return setResults([]);
    searchUsers(dq).then(setResults).catch(() => setResults([]));
  }, [dq]);

  function toggle(u: User) {
    setSelected((arr) =>
      arr.some((x) => x.id === u.id) ? arr.filter((x) => x.id !== u.id) : [...arr, u]
    );
  }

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
        <Input
          placeholder="Search users to add"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>

      {selected.length > 0 && (
        <div className="px-3 pb-2 flex gap-2 overflow-x-auto no-scrollbar">
          {selected.map((u) => (
            <div key={u.id} className="flex flex-col items-center w-14 shrink-0">
              <Avatar src={u.avatar_url} name={u.username} size="md" />
              <div className="text-[11px] truncate w-14 text-center">{u.username}</div>
            </div>
          ))}
        </div>
      )}

      <div className="border-t border-border">
        {results.map((u) => {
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
                {u.full_name && <div className="text-xs text-muted truncate">{u.full_name}</div>}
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
        })}
      </div>
    </AppLayout>
  );
}
