import { getMediaUrl, initials } from "@/utils/format";

interface Props {
  src?: string | null;
  name?: string | null;
  size?: "xs" | "sm" | "md" | "lg" | "xl";
  online?: boolean;
  ring?: boolean;
  unviewed?: boolean;
  className?: string;
}

const sizes = {
  xs: "w-6 h-6 text-[10px]",
  sm: "w-8 h-8 text-xs",
  md: "w-10 h-10 text-sm",
  lg: "w-14 h-14 text-base",
  xl: "w-24 h-24 text-2xl",
};

export function Avatar({ src, name, size = "md", online, ring, unviewed, className = "" }: Props) {
  const url = getMediaUrl(src ?? null);
  const init = initials(name);
  const ringClass = unviewed
    ? "p-[2px] bg-gradient-to-tr from-pink-500 via-fuchsia-500 to-amber-400 rounded-full"
    : ring
    ? "p-[2px] bg-border rounded-full"
    : "";

  const inner = (
    <div
      className={`relative rounded-full overflow-hidden bg-card flex items-center justify-center select-none ${sizes[size]}`}
    >
      {url ? (
        <img src={url} alt="" className="w-full h-full object-cover" />
      ) : (
        <span className="font-semibold">{init}</span>
      )}
      {online && (
        <span className="absolute right-0 bottom-0 w-2.5 h-2.5 bg-green-500 rounded-full ring-2 ring-bg" />
      )}
    </div>
  );

  return (
    <div className={`relative ${className}`}>
      {ringClass ? (
        <div className={ringClass}>
          <div className="bg-bg rounded-full p-[2px]">{inner}</div>
        </div>
      ) : (
        inner
      )}
    </div>
  );
}
