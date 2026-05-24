import { ButtonHTMLAttributes } from "react";
import { Loader2 } from "lucide-react";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  full?: boolean;
}

const variantClasses: Record<Variant, string> = {
  primary: "bg-accent text-white active:bg-accent/90 disabled:bg-accent/50",
  secondary: "border border-border text-text active:bg-card disabled:opacity-60",
  ghost: "text-text active:bg-card disabled:opacity-60",
  danger: "bg-danger text-white active:bg-danger/90 disabled:bg-danger/60",
};

const sizeClasses: Record<Size, string> = {
  sm: "px-3 h-8 text-sm",
  md: "px-4 h-10 text-sm",
  lg: "px-5 h-12 text-base",
};

export function Button({
  variant = "primary",
  size = "md",
  loading,
  full,
  className = "",
  children,
  disabled,
  ...rest
}: Props) {
  return (
    <button
      {...rest}
      disabled={loading || disabled}
      className={`inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-all duration-150 ${
        variantClasses[variant]
      } ${sizeClasses[size]} ${full ? "w-full" : ""} ${className}`}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin" />}
      {children}
    </button>
  );
}
