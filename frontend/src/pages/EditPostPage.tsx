import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, ImagePlus, X } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Skeleton } from "@/components/ui/Skeleton";
import { getPost, updatePost, replacePostMedia } from "@/api/posts";
import { uploadFile } from "@/api/media";
import { useAuth } from "@/store/authStore";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";
import { getMediaUrl } from "@/utils/format";
import type { Post } from "@/types";

interface MediaSlot {
  // existing url or new upload url
  url: string;
  /** Local preview (object url for a freshly added file) */
  preview: string;
  isNew: boolean;
}

export default function EditPostPage() {
  const { postId } = useParams<{ postId: string }>();
  const id = Number(postId);
  const nav = useNavigate();
  const me = useAuth((s) => s.me);

  const [post, setPost] = useState<Post | null>(null);
  const [caption, setCaption] = useState("");
  const [location, setLocation] = useState("");
  const [commentsDisabled, setCommentsDisabled] = useState(false);
  const [hideLikes, setHideLikes] = useState(false);
  const [media, setMedia] = useState<MediaSlot[]>([]);
  const [mediaDirty, setMediaDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!id) return;
    getPost(id)
      .then((p) => {
        if (me && p.author.id !== me.id) {
          toast("You can edit only your posts", "error");
          nav(-1);
          return;
        }
        setPost(p);
        setCaption(p.caption || "");
        setLocation(p.location || "");
        setCommentsDisabled(p.comments_disabled);
        setHideLikes(p.hide_likes);
        setMedia(
          p.media.map((m) => ({
            url: m.url,
            preview: getMediaUrl(m.url),
            isNew: false,
          }))
        );
      })
      .catch((e) => {
        toast(apiErrorMessage(e), "error");
        nav(-1);
      });
  }, [id, me, nav]);

  async function onAddFiles(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files || []);
    e.target.value = "";
    if (!files.length) return;
    if (media.length + files.length > 10) {
      toast("Up to 10 media items", "error");
      return;
    }
    try {
      for (const f of files) {
        const r = await uploadFile(f);
        setMedia((arr) => [
          ...arr,
          { url: r.url, preview: getMediaUrl(r.url), isNew: true },
        ]);
      }
      setMediaDirty(true);
    } catch (err) {
      toast(apiErrorMessage(err), "error");
    }
  }

  function removeAt(i: number) {
    setMedia((arr) => arr.filter((_, idx) => idx !== i));
    setMediaDirty(true);
  }

  async function save() {
    if (media.length === 0) {
      toast("Add at least one photo", "error");
      return;
    }
    setSaving(true);
    try {
      await updatePost(id, {
        caption,
        location,
        comments_disabled: commentsDisabled,
        hide_likes: hideLikes,
      });
      if (mediaDirty) {
        await replacePostMedia(
          id,
          media.map((m) => m.url)
        );
      }
      toast("Post updated", "success");
      nav(`/posts/${id}`);
    } catch (e) {
      toast(apiErrorMessage(e), "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppLayout hideBottomNav>
      <header className="sticky top-0 z-30 bg-bg/95 backdrop-blur border-b border-border h-12 flex items-center px-3 gap-2">
        <button onClick={() => nav(-1)} className="-ml-1 p-1">
          <ArrowLeft className="w-5 h-5" />
        </button>
        <h1 className="font-semibold text-base">Edit Post</h1>
      </header>

      {!post ? (
        <div className="p-3 space-y-3">
          <Skeleton className="aspect-square w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      ) : (
        <div className="p-3 space-y-3">
          {/* Media editor */}
          <div className="grid grid-cols-3 gap-1">
            {media.map((m, i) => (
              <div key={`${m.url}-${i}`} className="relative aspect-square">
                <img
                  src={m.preview}
                  alt=""
                  className="w-full h-full object-cover rounded-md"
                />
                <button
                  onClick={() => removeAt(i)}
                  className="absolute top-1 right-1 bg-black/70 rounded-full p-0.5"
                >
                  <X className="w-3 h-3 text-white" />
                </button>
                {m.isNew && (
                  <span className="absolute bottom-1 left-1 text-[10px] bg-accent text-white px-1 rounded">
                    new
                  </span>
                )}
              </div>
            ))}
            {media.length < 10 && (
              <button
                onClick={() => fileRef.current?.click()}
                className="aspect-square rounded-md border border-dashed border-border flex items-center justify-center text-muted active:bg-card"
              >
                <ImagePlus className="w-5 h-5" />
              </button>
            )}
          </div>
          <input
            ref={fileRef}
            type="file"
            accept="image/*,video/*"
            multiple
            className="hidden"
            onChange={onAddFiles}
          />

          <div>
            <div className="text-xs text-muted mb-1">Caption</div>
            <textarea
              value={caption}
              onChange={(e) => setCaption(e.target.value)}
              rows={4}
              className="w-full bg-card border border-border rounded-lg p-3 text-sm outline-none focus:border-accent resize-none"
            />
          </div>
          <Input
            label="Location"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
          />

          <label className="flex items-center justify-between bg-card border border-border rounded-lg px-3 py-2.5">
            <div>
              <div className="text-sm font-medium">Disable comments</div>
              <div className="text-xs text-muted">Nobody can comment on this post.</div>
            </div>
            <input
              type="checkbox"
              checked={commentsDisabled}
              onChange={(e) => setCommentsDisabled(e.target.checked)}
              className="w-5 h-5 accent-accent"
            />
          </label>

          <label className="flex items-center justify-between bg-card border border-border rounded-lg px-3 py-2.5">
            <div>
              <div className="text-sm font-medium">Hide like count</div>
              <div className="text-xs text-muted">Only you will see how many likes.</div>
            </div>
            <input
              type="checkbox"
              checked={hideLikes}
              onChange={(e) => setHideLikes(e.target.checked)}
              className="w-5 h-5 accent-accent"
            />
          </label>

          <Button full size="lg" loading={saving} onClick={save}>
            Save changes
          </Button>
        </div>
      )}
    </AppLayout>
  );
}
