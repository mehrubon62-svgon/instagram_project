import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ImagePlus, Globe, Lock, Star } from "lucide-react";
import { AppLayout } from "@/components/shared/AppLayout";
import { Button } from "@/components/ui/Button";
import { uploadFile } from "@/api/media";
import { createStory } from "@/api/stories";
import { toast } from "@/store/toastStore";
import { apiErrorMessage } from "@/api/client";

export default function CreateStoryPage() {
  const nav = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string>("");
  const [caption, setCaption] = useState("");
  const [audience, setAudience] = useState<"public" | "followers" | "close_friends">("public");
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  function onSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (!f) return;
    setFile(f);
    setPreview(URL.createObjectURL(f));
  }

  async function publish() {
    if (!file) {
      toast("Please select a photo or video", "error");
      return;
    }
    setLoading(true);
    try {
      const m = await uploadFile(file);
      await createStory({
        media_url: m.url,
        caption: caption || undefined,
        audience,
        type: file.type.startsWith("video/") ? "video" : "image",
      });
      toast("Story posted", "success");
      nav("/feed");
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
        <h1 className="font-semibold text-base">New Story</h1>
      </header>

      <input
        ref={inputRef}
        type="file"
        accept="image/*,video/*"
        className="hidden"
        onChange={onSelect}
      />

      {!preview ? (
        <button
          onClick={() => inputRef.current?.click()}
          className="m-3 aspect-[9/16] w-[calc(100%-1.5rem)] rounded-xl border border-dashed border-border flex flex-col items-center justify-center gap-2 text-muted active:bg-card"
        >
          <ImagePlus className="w-8 h-8" />
          <span className="text-sm">Tap to select photo or video</span>
        </button>
      ) : (
        <div className="m-3 relative aspect-[9/16] rounded-xl overflow-hidden bg-black">
          {file?.type.startsWith("video/") ? (
            <video src={preview} className="w-full h-full object-contain" controls />
          ) : (
            <img src={preview} alt="" className="w-full h-full object-contain" />
          )}
        </div>
      )}

      <div className="px-3">
        <input
          value={caption}
          onChange={(e) => setCaption(e.target.value)}
          placeholder="Add a caption (optional)"
          className="w-full h-10 px-3 rounded-lg bg-card border border-border outline-none text-sm"
        />

        <div className="mt-3">
          <div className="text-xs text-muted mb-1">Audience</div>
          <div className="flex gap-2">
            {[
              { v: "public", label: "Public", I: Globe },
              { v: "followers", label: "Followers", I: Lock },
              { v: "close_friends", label: "Close friends", I: Star },
            ].map(({ v, label, I }) => (
              <button
                key={v}
                onClick={() => setAudience(v as typeof audience)}
                className={`flex-1 py-2.5 rounded-lg flex items-center justify-center gap-1 text-xs ${
                  audience === v
                    ? "bg-accent text-white"
                    : "bg-card border border-border text-muted"
                }`}
              >
                <I className="w-4 h-4" />
                {label}
              </button>
            ))}
          </div>
        </div>

        <Button full size="lg" loading={loading} onClick={publish} className="mt-4">
          Share Story
        </Button>
      </div>
    </AppLayout>
  );
}
