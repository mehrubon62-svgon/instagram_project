import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, LogOut, Trash2, UserMinus, ShieldCheck, Shield } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import {
  deleteGroup,
  getChat,
  kickMember,
  leaveGroup,
  setMemberRole,
  updateGroup,
} from "@/api/chats";
import { useAuth } from "@/store/authStore";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import type { Chat } from "@/types";

export default function GroupSettingsPage() {
  const { chatId } = useParams<{ chatId: string }>();
  const id = Number(chatId);
  const me = useAuth((s) => s.me);
  const nav = useNavigate();
  const [chat, setChat] = useState<Chat | null>(null);
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!id) return;
    getChat(id).then((c) => {
      setChat(c);
      setName(c.name || "");
    }).catch(() => nav("/chats"));
  }, [id, nav]);

  if (!chat || !me) return null;
  const myRole = chat.participants.find((p) => p.user.id === me.id)?.role;
  const canManage = myRole === "owner" || myRole === "admin";
  const isOwner = myRole === "owner";

  async function save() {
    setSaving(true);
    try {
      const c = await updateGroup(id, { name });
      setChat(c);
      toast("Saved", "success");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setSaving(false);
    }
  }

  async function kick(userId: number) {
    try {
      await kickMember(id, userId);
      setChat((c) =>
        c
          ? { ...c, participants: c.participants.filter((p) => p.user.id !== userId) }
          : c
      );
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function changeRole(userId: number, role: "admin" | "member") {
    try {
      await setMemberRole(id, userId, role);
      setChat((c) =>
        c
          ? {
              ...c,
              participants: c.participants.map((p) =>
                p.user.id === userId ? { ...p, role } : p
              ),
            }
          : c
      );
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function leave() {
    try {
      await leaveGroup(id);
      nav("/chats");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function destroy() {
    if (!confirm("Delete this group? All messages will be lost.")) return;
    try {
      await deleteGroup(id);
      nav("/chats");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Group Settings</h1>
      </header>

      <div className="p-3 space-y-3">
        <Input
          label="Group name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={!canManage}
        />
        {canManage && (
          <Button full size="md" loading={saving} onClick={save}>
            Save
          </Button>
        )}
      </div>

      <div className="px-3 pt-2 pb-1 text-xs uppercase text-muted">
        Members ({chat.participants.length})
      </div>
      <div className="divide-y divide-border">
        {chat.participants.map((p) => {
          const isMe = p.user.id === me.id;
          return (
            <div key={p.user.id} className="flex items-center gap-3 px-3 py-2">
              <Avatar src={p.user.avatar_url} name={p.user.username} size="md" />
              <div className="flex-1 min-w-0">
                <div className="text-sm font-semibold flex items-center gap-1 truncate">
                  {p.user.username}
                  {p.role !== "member" && (
                    <span className="text-[10px] uppercase text-muted ml-1">{p.role}</span>
                  )}
                </div>
                {p.user.full_name && (
                  <div className="text-xs text-muted truncate">{p.user.full_name}</div>
                )}
              </div>
              {!isMe && isOwner && p.role !== "owner" && (
                <>
                  <button
                    onClick={() =>
                      changeRole(p.user.id, p.role === "admin" ? "member" : "admin")
                    }
                    className="p-1.5 text-muted"
                    title={p.role === "admin" ? "Demote to member" : "Promote to admin"}
                  >
                    {p.role === "admin" ? (
                      <Shield className="w-5 h-5" />
                    ) : (
                      <ShieldCheck className="w-5 h-5" />
                    )}
                  </button>
                  <button onClick={() => kick(p.user.id)} className="p-1.5 text-danger">
                    <UserMinus className="w-5 h-5" />
                  </button>
                </>
              )}
              {!isMe && !isOwner && canManage && p.role === "member" && (
                <button onClick={() => kick(p.user.id)} className="p-1.5 text-danger">
                  <UserMinus className="w-5 h-5" />
                </button>
              )}
            </div>
          );
        })}
      </div>

      <div className="p-3 border-t border-border space-y-2 mt-4">
        {!isOwner && (
          <Button full variant="danger" onClick={leave}>
            <LogOut className="w-4 h-4" /> Leave Group
          </Button>
        )}
        {isOwner && (
          <Button full variant="danger" onClick={destroy}>
            <Trash2 className="w-4 h-4" /> Delete Group
          </Button>
        )}
      </div>
    </AppLayout>
  );
}
