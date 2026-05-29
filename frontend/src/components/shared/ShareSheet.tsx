import { useEffect, useState } from "react";
import { Send, Search, Users, Check } from "lucide-react";
import { BottomSheet } from "@/components/ui/BottomSheet";
import { Button } from "@/components/ui/Button";
import { Avatar } from "@/components/ui/Avatar";
import { getChats } from "@/api/chats";
import { searchUsers } from "@/api/users";
import { sharePost, shareReel } from "@/api/share";
import { useDebounce } from "@/hooks/useDebounce";
import type { Chat, User } from "@/types";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

interface Props {
  open: boolean;
  onClose: () => void;
  postId?: number;
  reelId?: number;
}

interface Target {
  kind: "chat" | "user";
  id: number;
  label: string;
  avatar?: string | null;
  isGroup?: boolean;
}

export function ShareSheet({ open, onClose, postId, reelId }: Props) {
  const [chats, setChats] = useState<Chat[]>([]);
  const [search, setSearch] = useState<User[]>([]);
  const [q, setQ] = useState("");
  const dq = useDebounce(q, 300);
  const [selectedChats, setSelectedChats] = useState<Set<number>>(new Set());
  const [selectedUsers, setSelectedUsers] = useState<Set<number>>(new Set());
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);

  useEffect(() => {
    if (!open) return;
    setSelectedChats(new Set());
    setSelectedUsers(new Set());
    setQ("");
    setText("");
    getChats().then((d) => setChats(d.items)).catch(() => setChats([]));
  }, [open]);

  useEffect(() => {
    if (!dq.trim()) {
      setSearch([]);
      return;
    }
    searchUsers(dq).then(setSearch).catch(() => setSearch([]));
  }, [dq]);

  function toggleChat(id: number) {
    setSelectedChats((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  }

  function toggleUser(id: number) {
    setSelectedUsers((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  }

  const totalSelected = selectedChats.size + selectedUsers.size;

  async function send() {
    if (totalSelected === 0) return;
    setSending(true);
    try {
      const targets = {
        chat_ids: Array.from(selectedChats),
        user_ids: Array.from(selectedUsers),
        text: text.trim() || undefined,
      };
      if (postId) await sharePost(postId, targets);
      if (reelId) await shareReel(reelId, targets);
      toast(`Sent to ${totalSelected} ${totalSelected === 1 ? "chat" : "chats"}`, "success");
      onClose();
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setSending(false);
    }
  }

  return (
    <BottomSheet open={open} onClose={onClose} title="Send to">
      <div className="px-3 pt-3 pb-2 sticky top-0 bg-surface z-10">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search users"
            className="w-full h-10 pl-9 pr-3 rounded-lg bg-card border border-border outline-none text-sm"
          />
        </div>
      </div>

      <div className="max-h-[55vh] overflow-y-auto">
        {q.trim() ? (
          // search results — people get added as user_ids
          search.length === 0 ? (
            <div className="p-6 text-center text-muted text-sm">No users found</div>
          ) : (
            search.map((u) => {
              const sel = selectedUsers.has(u.id);
              return (
                <button
                  key={u.id}
                  onClick={() => toggleUser(u.id)}
                  className="w-full flex items-center gap-3 px-3 py-2 active:bg-card text-left"
                >
                  <Avatar src={u.avatar_url} name={u.username} size="md" />
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-semibold truncate">{u.username}</div>
                    {u.full_name && (
                      <div className="text-xs text-muted truncate">{u.full_name}</div>
                    )}
                  </div>
                  <CheckCircle selected={sel} />
                </button>
              );
            })
          )
        ) : (
          <>
            {chats.length === 0 && (
              <div className="p-6 text-center text-muted text-sm">No chats yet</div>
            )}
            {chats.map((c) => {
              const sel = selectedChats.has(c.id);
              const title =
                c.type === "group" ? c.name || "Group" : c.peer?.username || "Chat";
              return (
                <button
                  key={c.id}
                  onClick={() => toggleChat(c.id)}
                  className="w-full flex items-center gap-3 px-3 py-2 active:bg-card text-left"
                >
                  {c.type === "group" ? (
                    <div className="w-10 h-10 rounded-full bg-card flex items-center justify-center">
                      <Users className="w-5 h-5 text-muted" />
                    </div>
                  ) : (
                    <Avatar src={c.peer?.avatar_url} name={c.peer?.username} size="md" />
                  )}
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-semibold truncate">{title}</div>
                    <div className="text-xs text-muted truncate">
                      {c.type === "group" ? `${c.participants_count} members` : "Direct"}
                    </div>
                  </div>
                  <CheckCircle selected={sel} />
                </button>
              );
            })}
          </>
        )}
      </div>

      <div className="border-t border-border p-3 space-y-2 bg-surface">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Add a message (optional)"
          className="w-full h-10 px-3 rounded-lg bg-card border border-border outline-none text-sm"
        />
        <button
          onClick={send}
          disabled={totalSelected === 0 || sending}
          className="w-full h-12 rounded-lg bg-accent text-white font-semibold text-base flex items-center justify-center gap-2 active:bg-accent/90 disabled:bg-card disabled:text-muted disabled:cursor-not-allowed"
        >
          {sending ? (
            <>Sending…</>
          ) : (
            <>
              <Send className="w-4 h-4" />
              Send{totalSelected > 0 ? ` (${totalSelected})` : ""}
            </>
          )}
        </button>
      </div>
    </BottomSheet>
  );
}

function CheckCircle({ selected }: { selected: boolean }) {
  return (
    <div
      className={`w-6 h-6 rounded-full border ${
        selected ? "bg-accent border-accent" : "border-border"
      } flex items-center justify-center`}
    >
      {selected && <Check className="w-4 h-4 text-white" />}
    </div>
  );
}
