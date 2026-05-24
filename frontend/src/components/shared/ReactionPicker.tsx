import { useState } from "react";

const EMOJIS = ["❤️", "😂", "😮", "😢", "🔥", "👏", "🥳", "💯"];

interface Props {
  current: string | null;
  onPick: (emoji: string) => void;
  /** Маленькая кнопка-триггер */
  trigger?: React.ReactNode;
  /** Показывать крупно как ряд */
  inline?: boolean;
}

export function ReactionPicker({ current, onPick, trigger, inline }: Props) {
  const [open, setOpen] = useState(false);

  if (inline) {
    return (
      <div className="flex gap-1.5 flex-wrap">
        {EMOJIS.map((e) => (
          <button
            key={e}
            onClick={() => onPick(e)}
            className={`text-xl rounded-full w-9 h-9 flex items-center justify-center transition-transform active:scale-110 ${
              current === e ? "bg-accent/20 ring-1 ring-accent" : "bg-card border border-border"
            }`}
          >
            {e}
          </button>
        ))}
      </div>
    );
  }

  return (
    <div className="relative">
      <button onClick={() => setOpen((v) => !v)}>
        {trigger ?? (
          <span className="text-xl">{current || "🙂"}</span>
        )}
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute bottom-full mb-1 right-0 z-50 bg-surface border border-border rounded-full shadow-lg flex gap-1 px-2 py-1.5 animate-fade-up">
            {EMOJIS.map((e) => (
              <button
                key={e}
                onClick={() => {
                  onPick(e);
                  setOpen(false);
                }}
                className="text-xl active:scale-125 transition-transform px-1"
              >
                {e}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
