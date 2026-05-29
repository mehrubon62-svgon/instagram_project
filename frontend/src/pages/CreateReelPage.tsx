import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Film, X } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Button } from "@/components/ui/Button";
import { uploadFile } from "@/api/media";
import { api } from "@/api/client";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function CreateReelPage() {
  const nav = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [caption, setCaption] = useState("");
  const [duration, setDuration] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);

  function onSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    if (!f.type.startsWith("video/")) {
      toast("Please select a video file", "error");
      return;
    }
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  useEffect(() => {
    const v = videoRef.current;
    if (!v) return;
    const onMeta = () => setDuration(Math.round(v.duration));
    v.addEventListener("loadedmetadata", onMeta);
    return () => v.removeEventListener("loadedmetadata", onMeta);
  }, [preview]);

  function reset() {
    setFile(null);
    setPreview("");
    setDuration(null);
  }

  async function publish() {
    if (!file) {
      toast("Please select a video", "error");
      return;
    }
    setLoading(true);
    try {
      const m = await uploadFile(file);
      await api.post("/reels", {
        video_url: m.url,
        caption: caption || undefined,
        duration,
      });
      toast("Reel posted", "success");
      nav("/reels");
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
        <h1 className="font-semibold text-base">New Reel</h1>
        <button
          onClick={publish}
          disabled={loading || !file}
          className="ml-auto text-accent text-sm font-semibold disabled:text-muted"
        >
          {loading ? "Posting…" : "Share"}
        </button>
      </header>

      <input
        ref={inputRef}
        type="file"
        accept="video/*"
        className="hidden"
        onChange={onSelect}
      />

      {!preview ? (
        <button
          onClick={() => inputRef.current?.click()}
          className="m-3 aspect-[9/16] w-[calc(100%-1.5rem)] rounded-xl border border-dashed border-border flex flex-col items-center justify-center gap-2 text-muted active:bg-card"
        >
          <Film className="w-10 h-10" />
          <span className="text-sm">Tap to select a video</span>
          <span className="text-[11px] text-muted/70">Vertical format works best</span>
        </button>
      ) : (
        <div className="m-3 relative aspect-[9/16] rounded-xl overflow-hidden bg-black">
          <video
            ref={videoRef}
            src={preview}
            className="w-full h-full object-contain"
            controls
            playsInline
          />
          <button
            onClick={reset}
            className="absolute top-2 right-2 bg-black/70 rounded-full p-1.5"
          >
            <X className="w-4 h-4 text-white" />
          </button>
          {duration && (
            <div className="absolute bottom-2 left-2 bg-black/70 rounded px-2 py-0.5 text-[11px] text-white">
              {duration}s
            </div>
          )}
        </div>
      )}

      <div className="px-3 pb-6">
        <textarea
          value={caption}
          onChange={(e) => setCaption(e.target.value)}
          placeholder="Write a caption…"
          rows={3}
          className="w-full bg-card border border-border rounded-lg p-3 text-sm outline-none focus:border-accent resize-none"
        />
        <Button full size="lg" loading={loading} onClick={publish} disabled={!file} className="mt-3">
          Share Reel
        </Button>
      </div>
    </AppLayout>
  );
}
