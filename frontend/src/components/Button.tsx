import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "ghost";

const styles: Record<Variant, string> = {
  primary:
    "bg-accent text-white hover:bg-accent-hover disabled:bg-line-strong disabled:text-white disabled:cursor-not-allowed",
  secondary:
    "bg-surface text-ink border border-line-strong hover:bg-canvas disabled:text-ink-3 disabled:cursor-not-allowed",
  ghost: "text-ink-2 hover:text-ink hover:bg-canvas",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type="button"
      className={`inline-flex items-center justify-center gap-2 rounded-md px-4 h-9 text-sm font-medium transition-colors ${styles[variant]} ${className}`}
      {...props}
    />
  );
}
