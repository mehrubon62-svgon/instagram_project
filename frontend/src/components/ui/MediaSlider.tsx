import { useRef, useState } from "react";
import type { Media } from "@/types";
import { getMediaUrl } from "@/utils/format";

interface Props {
  media: Media[];
}

export function MediaSlider({ media }: Props) {
  const [idx, setIdx] = useState(0);
  const ref = useRef<HTMLDivElement>(null);

  if (media.length === 0) return null;

  const onScroll = () => {
    if (!ref.current) return;
    const w = ref.current.clientWidth;
    setIdx(Math.round(ref.current.scrollLeft / w));
  };

  return (
    <div className="relative w-full">
      <div
        ref={ref}
        onScroll={onScroll}
        className="flex overflow-x-auto snap-x snap-mandatory no-scrollbar"
      >
        {media.map((m) => (
          <div
            key={m.id}
            className="snap-start shrink-0 w-full aspect-square bg-black"
          >
            {m.type === "video" ? (
              <video
                src={getMediaUrl(m.url)}
                className="w-full h-full object-cover"
                playsInline
                controls
              />
            ) : (
              <img
                src={getMediaUrl(m.url)}
                alt=""
                className="w-full h-full object-cover"
              />
            )}
          </div>
        ))}
      </div>
      {media.length > 1 && (
        <div className="absolute bottom-2 left-1/2 -translate-x-1/2 flex gap-1">
          {media.map((_, i) => (
            <span
              key={i}
              className={`w-1.5 h-1.5 rounded-full ${
                i === idx ? "bg-white" : "bg-white/40"
              }`}
            />
          ))}
        </div>
      )}
    </div>
  );
}
