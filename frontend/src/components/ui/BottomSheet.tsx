import { ReactNode, useEffect } from "react";

interface Props {
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  title?: string;
}

export function BottomSheet({ open, onClose, children, title }: Props) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative bg-surface w-full max-w-app rounded-t-2xl border-t border-border max-h-[85vh] overflow-y-auto animate-slide-up">
        <div className="flex justify-center pt-2">
          <div className="w-10 h-1 rounded-full bg-border" />
        </div>
        {title && (
          <div className="text-center font-semibold py-2 border-b border-border">
            {title}
          </div>
        )}
        {children}
      </div>
    </div>
  );
}
