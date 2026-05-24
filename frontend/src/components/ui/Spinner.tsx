import { Loader2 } from "lucide-react";

export function Spinner({ size = 16 }: { size?: number }) {
  return <Loader2 className="animate-spin text-muted" style={{ width: size, height: size }} />;
}
