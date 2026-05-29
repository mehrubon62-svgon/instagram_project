import { Loader2, ArrowDown } from "lucide-react";

interface Props {
  pull: number;
  refreshing: boolean;
  ready: boolean;
  /** Offset from the top of the container */
  topOffset?: number;
}

export function PullIndicator({ pull, refreshing, ready, topOffset = 48 }: Props) {
  const visible = pull > 0 || refreshing;
  if (!visible) return null;

  const translate = refreshing ? 50 : Math.min(pull, 110);
  const opacity = Math.min(1, (pull > 0 ? pull : 50) / 50);

  return (
    <div
      className="pointer-events-none absolute left-0 right-0 z-10 flex justify-center"
      style={{
        top: topOffset,
        transform: `translateY(${translate - 50}px)`,
        opacity,
        transition: refreshing ? "transform 0.2s, opacity 0.2s" : undefined,
      }}
    >
      <div className="bg-card border border-border rounded-full p-2 shadow-lg">
        {refreshing ? (
          <Loader2 className="w-4 h-4 text-accent animate-spin" />
        ) : (
          <ArrowDown
            className={`w-4 h-4 transition-transform duration-150 ${
              ready ? "rotate-180 text-accent" : "text-muted"
            }`}
          />
        )}
      </div>
    </div>
  );
}
