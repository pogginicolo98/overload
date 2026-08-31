import type { InputHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "min-h-11 w-full rounded-lg border border-slate-300 bg-white px-3",
        "focus-visible:border-slate-900 focus-visible:outline-2 focus-visible:outline-slate-900",
        "aria-invalid:border-red-600 aria-invalid:outline-red-600",
        className,
      )}
      {...props}
    />
  );
}
