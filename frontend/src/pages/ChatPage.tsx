import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Send,
  Users,
  Settings,
  Paperclip,
  X,
  CornerUpLeft,
  Smile,
  Trash2,
} from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Avatar } from "@/components/ui/Avatar";
import { BottomSheet } from "@/components/ui/BottomSheet";
import { Skeleton } from "@/components/ui/Skeleton";
import {
  deleteMessage,
  getChat,
  getMessages,
  readChat,
  toggleReaction,
  uploadChatFile,
} from "@/api/chats";
import type { Chat, Message } from "@/types";
import { useAuth } from "@/store/authStore";
import { useWS } from "@/store/wsStore";
import { formatBytes, formatDate, getMediaUrl } from "@/utils/format";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

const REACTIONS = ["❤️", "😂", "😮", "😢", "🔥", "👍"];

interface MessageWithReactions extends Message {
  reactions?: { emoji: string; user_id: number }[];
}

export default function ChatPage() {
  const { chatId } = useParams<{ chatId: string }>();
  const id = Number(chatId);
  const nav = useNavigate();
  const me = useAuth((s) => s.me);
  const send = useWS((s) => s.send);
  const subscribe = useWS((s) => s.subscribe);

  const [chat, setChat] = useState<Chat | null>(null);
  const [messages, setMessages] = useState<MessageWithReactions[] | null>(null);
  const [text, setText] = useState("");
  const [typingPeer, setTypingPeer] = useState(false);
  const [replyTo, setReplyTo] = useState<MessageWithReactions | null>(null);
  const [actionsFor, setActionsFor] = useState<MessageWithReactions | null>(null);
  const typingTimerRef = useRef<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const lastTypedAtRef = useRef(0);

  useEffect(() => {
    if (!id) return;
    getChat(id).then(setChat).catch(() => nav("/chats"));
    getMessages(id).then((d) => setMessages(d.items)).catch(() => setMessages([]));
    readChat(id).catch(() => {});
    send("chat:read", { chat_id: id });
  }, [id, send, nav]);

  // Scroll to bottom when messages change
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "auto" });
  }, [messages?.length]);

  // WebSocket events
  useEffect(() => {
    return subscribe((event, data) => {
      const d = data as {
        message?: Message;
        chat_id?: number;
        message_id?: number;
        is_typing?: boolean;
        reactions?: { emoji: string; user_id: number }[];
      };
      if (event === "message:new" && d.message?.chat_id === id) {
        setMessages((prev) => [...(prev || []), d.message!]);
        readChat(id).catch(() => {});
        send("chat:read", { chat_id: id });
      } else if (event === "message:sent" && d.message?.chat_id === id) {
        setMessages((prev) => [...(prev || []), d.message!]);
      } else if (event === "message:deleted" && d.chat_id === id) {
        setMessages((prev) =>
          prev?.map((m) =>
            m.id === d.message_id ? { ...m, is_deleted: true, text: null, media_url: null } : m
          ) || null
        );
      } else if (event === "message:reaction" && d.chat_id === id) {
        setMessages((prev) =>
          prev?.map((m) =>
            m.id === d.message_id ? { ...m, reactions: d.reactions } : m
          ) || null
        );
      } else if (event === "chat:typing" && d.chat_id === id) {
        setTypingPeer(true);
        if (typingTimerRef.current) clearTimeout(typingTimerRef.current);
        typingTimerRef.current = window.setTimeout(() => setTypingPeer(false), 3000);
      }
    });
  }, [id, subscribe, send]);

  function onSend() {
    if (!text.trim()) return;
    send("message:send", {
      chat_id: id,
      text: text.trim(),
      reply_to_id: replyTo?.id,
    });
    setText("");
    setReplyTo(null);
  }

  function onType(e: React.ChangeEvent<HTMLInputElement>) {
    setText(e.target.value);
    const now = Date.now();
    if (now - lastTypedAtRef.current > 1000) {
      lastTypedAtRef.current = now;
      send("chat:typing", { chat_id: id, is_typing: true });
    }
  }

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    e.target.value = "";
    try {
      const ct = f.type.startsWith("image/")
        ? "image"
        : f.type.startsWith("video/")
        ? "video"
        : "file";
      const m = await uploadChatFile(id, f, ct);
      setMessages((prev) => [...(prev || []), m]);
    } catch (err) {
      toast(apiErrorMessage(err), "error");
    }
  }

  async function onReact(emoji: string) {
    if (!actionsFor) return;
    try {
      const r = await toggleReaction(actionsFor.id, emoji);
      setMessages((prev) =>
        prev?.map((m) =>
          m.id === actionsFor.id
            ? { ...m, reactions: r.items.map((x) => ({ emoji: x.emoji, user_id: x.user.id })) }
            : m
        ) || null
      );
      setActionsFor(null);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  async function onDeleteMsg() {
    if (!actionsFor) return;
    try {
      await deleteMessage(actionsFor.id);
      setActionsFor(null);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    }
  }

  const title =
    chat?.type === "group" ? chat.name || "Group" : chat?.peer?.username || "Chat";

  function findById(mid: number | null) {
    if (!mid) return null;
    return messages?.find((m) => m.id === mid);
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        {chat?.type === "group" ? (
          <Users className="w-5 h-5 text-muted" />
        ) : (
          <Avatar src={chat?.peer?.avatar_url} name={chat?.peer?.username} size="sm" />
        )}
        <div className="flex flex-col">
          <span className="text-sm font-semibold">{title}</span>
          {typingPeer && <span className="text-[11px] text-accent">typing…</span>}
          {chat?.type === "group" && !typingPeer && (
            <span className="text-[11px] text-muted">{chat.participants_count} members</span>
          )}
        </div>
        {chat?.type === "group" && (
          <button
            onClick={() => nav(`/chats/${id}/settings`)}
            className="ml-auto p-1.5 text-muted"
          >
            <Settings className="w-5 h-5" />
          </button>
        )}
      </header>

      <div className="px-3 py-3 pb-32 space-y-2 min-h-[60vh]">
        {messages === null && (
          <div className="space-y-2">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-10 w-2/3" />
            ))}
          </div>
        )}
        {messages?.length === 0 && (
          <div className="text-center text-muted text-sm py-8">No messages yet. Say hi 👋</div>
        )}
        {messages?.map((m) => {
          const own = m.sender.id === me?.id;
          const reply = findById(m.reply_to_id);
          return (
            <div
              key={m.id}
              className={`flex gap-2 ${own ? "justify-end" : "justify-start"}`}
              onContextMenu={(e) => {
                e.preventDefault();
                if (!m.is_deleted) setActionsFor(m);
              }}
            >
              {!own && (
                <Avatar src={m.sender.avatar_url} name={m.sender.username} size="xs" />
              )}
              <div className="max-w-[75%] space-y-1">
                {chat?.type === "group" && !own && (
                  <div className="text-[11px] text-muted ml-2">{m.sender.username}</div>
                )}
                <button
                  onClick={() => !m.is_deleted && setActionsFor(m)}
                  className={`block text-left rounded-2xl px-3 py-2 text-sm ${
                    own ? "bg-accent text-white" : "bg-card"
                  } ${m.is_deleted ? "italic opacity-60" : ""}`}
                >
                  {reply && (
                    <div className="border-l-2 border-white/30 pl-2 mb-1 text-xs opacity-80">
                      <div className="font-semibold">{reply.sender.username}</div>
                      <div className="truncate max-w-[200px]">{reply.text || "[media]"}</div>
                    </div>
                  )}
                  {m.is_deleted ? (
                    "Message deleted"
                  ) : (
                    <>
                      {m.shared_post && (
                        <a
                          href={`/posts/${m.shared_post.id}`}
                          className="block mb-1 rounded-lg overflow-hidden border border-white/10"
                        >
                          {m.shared_post.cover_url && (
                            <img
                              src={getMediaUrl(m.shared_post.cover_url)}
                              alt=""
                              className="w-full max-w-[220px] aspect-square object-cover"
                            />
                          )}
                          <div className="px-2 py-1.5 bg-black/30">
                            <div className="text-[11px] opacity-80">
                              @{m.shared_post.author.username}
                            </div>
                            {m.shared_post.caption && (
                              <div className="text-xs line-clamp-2">
                                {m.shared_post.caption}
                              </div>
                            )}
                          </div>
                        </a>
                      )}
                      {m.shared_reel && (
                        <a
                          href={`/reels`}
                          className="block mb-1 rounded-lg overflow-hidden border border-white/10 relative"
                        >
                          {m.shared_reel.cover_url ? (
                            <img
                              src={getMediaUrl(m.shared_reel.cover_url)}
                              alt=""
                              className="w-full max-w-[220px] aspect-[9/16] object-cover"
                            />
                          ) : (
                            <video
                              src={getMediaUrl(m.shared_reel.video_url)}
                              muted
                              className="w-full max-w-[220px] aspect-[9/16] object-cover"
                            />
                          )}
                          <div className="absolute top-1 right-1 bg-black/60 rounded px-1.5 py-0.5 text-[10px]">
                            ▶ Reel
                          </div>
                          <div className="px-2 py-1.5 bg-black/30">
                            <div className="text-[11px] opacity-80">
                              @{m.shared_reel.user.username}
                            </div>
                            {m.shared_reel.caption && (
                              <div className="text-xs line-clamp-1">
                                {m.shared_reel.caption}
                              </div>
                            )}
                          </div>
                        </a>
                      )}
                      {m.content_type === "image" && m.media_url && (
                        <img
                          src={getMediaUrl(m.media_url)}
                          alt=""
                          className="rounded-md max-w-full mb-1"
                        />
                      )}
                      {m.content_type === "video" && m.media_url && (
                        <video
                          src={getMediaUrl(m.media_url)}
                          controls
                          className="rounded-md max-w-full mb-1"
                        />
                      )}
                      {m.content_type === "voice" && m.media_url && (
                        <audio src={getMediaUrl(m.media_url)} controls className="w-full" />
                      )}
                      {m.content_type === "file" && m.media_url && (
                        <a
                          href={getMediaUrl(m.media_url)}
                          download={m.file_name || ""}
                          className="flex items-center gap-2 underline text-xs"
                        >
                          📎 {m.file_name} {m.file_size ? `(${formatBytes(m.file_size)})` : ""}
                        </a>
                      )}
                      {m.text && <div className="whitespace-pre-wrap break-words">{m.text}</div>}
                      <div className="text-[10px] opacity-70 mt-0.5 text-right">
                        {formatDate(m.created_at)}
                      </div>
                    </>
                  )}
                </button>
                {m.reactions && m.reactions.length > 0 && (
                  <div className={`flex gap-1 ${own ? "justify-end" : "justify-start"}`}>
                    {Object.entries(
                      m.reactions.reduce<Record<string, number>>((acc, r) => {
                        acc[r.emoji] = (acc[r.emoji] || 0) + 1;
                        return acc;
                      }, {})
                    ).map(([e, c]) => (
                      <span
                        key={e}
                        className="text-xs bg-card border border-border rounded-full px-2 py-0.5"
                      >
                        {e} {c > 1 ? c : ""}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>

      {/* Reply preview */}
      {replyTo && (
        <div className="fixed bottom-14 left-1/2 -translate-x-1/2 w-full max-w-app bg-bg border-t border-border px-3 py-2 flex items-center gap-2">
          <CornerUpLeft className="w-4 h-4 text-accent" />
          <div className="flex-1 min-w-0">
            <div className="text-xs text-accent">Replying to {replyTo.sender.username}</div>
            <div className="text-xs text-muted truncate">{replyTo.text || "[media]"}</div>
          </div>
          <button onClick={() => setReplyTo(null)} className="p-1">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      <div className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-app bg-bg border-t border-border p-2 flex gap-2 items-center">
        <button onClick={() => fileInputRef.current?.click()} className="p-2 text-muted">
          <Paperclip className="w-5 h-5" />
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*,video/*,audio/*,*"
          className="hidden"
          onChange={onFile}
        />
        <input
          value={text}
          onChange={onType}
          onKeyDown={(e) => e.key === "Enter" && onSend()}
          placeholder="Message…"
          className="flex-1 h-10 px-3 rounded-full bg-card border border-border outline-none text-sm"
        />
        <button
          onClick={onSend}
          disabled={!text.trim()}
          className="h-10 w-10 rounded-full bg-accent disabled:bg-card flex items-center justify-center"
        >
          <Send className="w-4 h-4 text-white" />
        </button>
      </div>

      {/* Message actions */}
      <BottomSheet open={!!actionsFor} onClose={() => setActionsFor(null)}>
        {actionsFor && (
          <div>
            <div className="px-4 py-3 flex items-center justify-around">
              {REACTIONS.map((emoji) => (
                <button
                  key={emoji}
                  onClick={() => onReact(emoji)}
                  className="text-2xl active:scale-110 transition-transform"
                >
                  {emoji}
                </button>
              ))}
            </div>
            <button
              onClick={() => {
                setReplyTo(actionsFor);
                setActionsFor(null);
              }}
              className="w-full flex items-center gap-3 px-4 py-3.5 active:bg-card"
            >
              <CornerUpLeft className="w-5 h-5" />
              <span className="text-sm">Reply</span>
            </button>
            <button
              onClick={async () => {
                if (actionsFor.text)
                  await navigator.clipboard.writeText(actionsFor.text);
                setActionsFor(null);
              }}
              className="w-full flex items-center gap-3 px-4 py-3.5 active:bg-card"
            >
              <Smile className="w-5 h-5" />
              <span className="text-sm">Copy text</span>
            </button>
            {actionsFor.sender.id === me?.id && (
              <button
                onClick={onDeleteMsg}
                className="w-full flex items-center gap-3 px-4 py-3.5 active:bg-card text-danger"
              >
                <Trash2 className="w-5 h-5" />
                <span className="text-sm">Delete</span>
              </button>
            )}
          </div>
        )}
      </BottomSheet>
    </AppLayout>
  );
}
