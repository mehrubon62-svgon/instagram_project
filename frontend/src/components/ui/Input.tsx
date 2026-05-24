import { InputHTMLAttributes, forwardRef } from "react";

interface Props extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export const Input = forwardRef<HTMLInputElement, Props>(function Input(
  { label, error, className = "", ...rest },
  ref
) {
  return (
    <label className="block">
      {label && <span className="text-xs text-muted block mb-1">{label}</span>}
      <input
        ref={ref}
        {...rest}
        className={`w-full h-11 px-3 rounded-lg bg-card border border-border focus:border-accent outline-none text-text placeholder:text-muted ${className}`}
      />
      {error && <span className="text-xs text-danger mt-1 block">{error}</span>}
    </label>
  );
});
