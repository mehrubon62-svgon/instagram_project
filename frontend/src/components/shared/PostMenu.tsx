import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { BottomSheet } from "@/components/ui/BottomSheet";
import { Pin, PinOff, Archive, Trash2, Flag, Repeat2, Link2, Pencil } from "lucide-react";
import * as postsApi from "@/api/posts";
import * as archiveApi from "@/api/archive";
import { useAuth } from "@/store/authStore";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import type { Post } from "@/types";
import { ReportSheet } from "./ReportSheet";

interface Props {
  open: boolean;
  onClose: () => void;
  post: Post;
  onPostChanged?: (p: Post) => void;
  onPostDeleted?: () => void;
}

export function PostMenu({ open, onClose, post, onPostChanged, onPostDeleted }: Props) {
  const me = useAuth((s) => s.me);
  const isOwn = me?.id === post.author.id;
  const nav = useNavigate();
  const [reportOpen, setReportOpen] = useState(false);

  async function action(fn: () => Promise<void>, ok?: string) {
    try {
      await fn();
      if (ok) toast(ok, "success");
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      onClose();
    }
  }

  const Item = ({
    icon: Icon,
    label,
    danger,
    onClick,
  }: {
    icon: typeof Pin;
    label: string;
    danger?: boolean;
    onClick: () => void;
  }) => (
    <button
      onClick={onClick}
      className={`w-full flex items-center gap-3 px-4 py-3.5 active:bg-card text-left ${
        danger ? "text-danger" : "text-text"
      }`}
    >
      <Icon className="w-5 h-5" />
      <span className="text-sm">{label}</span>
    </button>
  );

  return (
    <>
      <BottomSheet open={open} onClose={onClose}>
        <div className="py-2">
          {isOwn && !post.is_archived && !post.is_repost && (
            <Item
              icon={Pencil}
              label="Edit post"
              onClick={() => {
                onClose();
                nav(`/posts/${post.id}/edit`);
              }}
            />
          )}
          {isOwn && !post.is_archived && (
            <Item
              icon={post.is_pinned ? PinOff : Pin}
              label={post.is_pinned ? "Unpin from profile" : "Pin to profile"}
              onClick={() =>
                action(async () => {
                  if (post.is_pinned) await postsApi.unpinPost(post.id);
                  else await postsApi.pinPost(post.id);
                  onPostChanged?.({ ...post, is_pinned: !post.is_pinned });
                }, post.is_pinned ? "Unpinned" : "Pinned")
              }
            />
          )}
          {!isOwn && (
            <Item
              icon={Repeat2}
              label="Repost"
              onClick={() =>
                action(async () => {
                  await postsApi.repostPost(post.id);
                }, "Reposted")
              }
            />
          )}
          <Item
            icon={Link2}
            label="Copy link"
            onClick={() =>
              action(async () => {
                await navigator.clipboard.writeText(`${window.location.origin}/posts/${post.id}`);
              }, "Link copied")
            }
          />
          {isOwn && !post.is_archived && (
            <Item
              icon={Archive}
              label="Archive"
              onClick={() =>
                action(async () => {
                  await archiveApi.archive(post.id);
                  onPostDeleted?.();
                }, "Archived")
              }
            />
          )}
          {isOwn && (
            <Item
              icon={Trash2}
              label="Delete"
              danger
              onClick={() =>
                action(async () => {
                  await postsApi.deletePost(post.id);
                  onPostDeleted?.();
                  nav(-1);
                }, "Deleted")
              }
            />
          )}
          {!isOwn && (
            <Item
              icon={Flag}
              label="Report"
              danger
              onClick={() => {
                onClose();
                setReportOpen(true);
              }}
            />
          )}
        </div>
      </BottomSheet>
      <ReportSheet
        open={reportOpen}
        onClose={() => setReportOpen(false)}
        targetType="post"
        targetId={post.id}
      />
    </>
  );
}
