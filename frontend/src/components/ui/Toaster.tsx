import { useToast } from "@/store/toastStore";

export function Toaster() {
  const { items } = useToast();
  return (
    <div className="fixed top-2 left-1/2 -translate-x-1/2 z-[100] flex flex-col gap-2 w-full max-w-app px-4 pointer-events-none">
      {items.map((t) => (
        <div
          key={t.id}
          className={`pointer-events-auto rounded-lg px-3 py-2 text-sm animate-fade-up shadow-lg ${
            t.kind === "success"
              ? "bg-emerald-600 text-white"
              : t.kind === "error"
              ? "bg-danger text-white"
              : "bg-card border border-border text-text"
          }`}
        >
          {t.text}
        </div>
      ))}
    </div>
  );
}
