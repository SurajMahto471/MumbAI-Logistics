import * as React from "react";

type Variant = "default" | "success" | "warning" | "destructive";

const variantClasses: Record<Variant, string> = {
  default: "bg-slate-800 text-slate-100",
  success: "bg-emerald-500/10 text-emerald-300 border-emerald-500/40",
  warning: "bg-amber-500/10 text-amber-300 border-amber-500/40",
  destructive: "bg-red-500/10 text-red-300 border-red-500/40",
};

export function Badge({
  variant = "default",
  className,
  ...props
}: React.HTMLAttributes<HTMLSpanElement> & { variant?: Variant }) {
  return (
    <span
      {...props}
      className={
        "inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium " +
        variantClasses[variant] +
        " " +
        (className ?? "")
      }
    />
  );
}

