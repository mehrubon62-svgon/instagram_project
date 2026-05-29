import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, ImagePlus, X, Film, Sparkles, Image as ImageIcon } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Button } from "@/components/ui/Button";
import { uploadPostMultipart } from "@/api/posts";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function CreatePostPage() {
  const nav = useNavigate();
  const [files, setFiles] = useState<File[]>([]);
  const [previews, setPreviews] = useState<string[]>([]);
  const [caption, setCaption] = useState("");
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  function onSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const list = Array.from(e.target.files || []).slice(0, 10);
    setFiles(list);
    setPreviews(list.map((f) => URL.createObjectURL(f)));
  }

  function remove(i: number) {
    setFiles((arr) => arr.filter((_, idx) => idx !== i));
    setPreviews((arr) => arr.filter((_, idx) => idx !== i));
  }

  async function publish() {
    if (files.length === 0) {
      toast("Please select at least one file", "error");
      return;
    }
    setLoading(true);
    try {
      const post = await uploadPostMultipart(files, caption);
      toast("Posted", "success");
      nav(`/posts/${post.id}`);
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
        <h1 className="font-semibold text-base">New Post</h1>
        <button
          onClick={publish}
          disabled={loading || files.length === 0}
          className="ml-auto text-accent text-sm font-semibold disabled:text-muted"
        >
          {loading ? "Posting…" : "Share"}
        </button>
      </header>

      {/* Quick-switch type */}
      <div className="flex gap-2 px-3 pt-3">
        <div className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-accent text-white text-sm font-medium">
          <ImageIcon className="w-4 h-4" />
          Post
        </div>
        <Link
          to="/reels/create"
          className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-card border border-border text-sm text-muted active:bg-bg"
        >
          <Film className="w-4 h-4" />
          Reel
        </Link>
        <Link
          to="/stories/create"
          className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-card border border-border text-sm text-muted active:bg-bg"
        >
          <Sparkles className="w-4 h-4" />
          Story
        </Link>
      </div>

      <input
        ref={inputRef}
        type="file"
        multiple
        accept="image/*,video/*"
        className="hidden"
        onChange={onSelect}
      />

      {previews.length === 0 ? (
        <button
          onClick={() => inputRef.current?.click()}
          className="m-3 aspect-square w-[calc(100%-1.5rem)] rounded-xl border border-dashed border-border flex flex-col items-center justify-center gap-2 text-muted active:bg-card"
        >
          <ImagePlus className="w-8 h-8" />
          <span className="text-sm">Tap to select photos or videos</span>
        </button>
      ) : (
        <div className="p-3 grid grid-cols-3 gap-1">
          {previews.map((p, i) => (
            <div key={i} className="relative aspect-square">
              <img src={p} alt="" className="w-full h-full object-cover rounded-md" />
              <button
                onClick={() => remove(i)}
                className="absolute top-1 right-1 bg-black/70 rounded-full p-0.5"
              >
                <X className="w-3 h-3" />
              </button>
            </div>
          ))}
          {previews.length < 10 && (
            <button
              onClick={() => inputRef.current?.click()}
              className="aspect-square rounded-md border border-dashed border-border flex items-center justify-center text-muted active:bg-card"
            >
              <ImagePlus className="w-5 h-5" />
            </button>
          )}
        </div>
      )}

      <div className="px-3">
        <textarea
          value={caption}
          onChange={(e) => setCaption(e.target.value)}
          placeholder="Write a caption…"
          rows={4}
          className="w-full bg-card border border-border rounded-lg p-3 text-sm outline-none focus:border-accent resize-none"
        />
      </div>

      <div className="px-3 mt-3 pb-6">
        <Button full size="lg" loading={loading} onClick={publish} disabled={files.length === 0}>
          Share
        </Button>
      </div>
    </AppLayout>
  );
}
