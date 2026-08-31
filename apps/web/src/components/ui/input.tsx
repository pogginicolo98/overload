import type { InputHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "min-h-11 w-full rounded-lg border border-main/30 bg-white px-3 text-main",
        "focus-visible:border-main focus-visible:outline-2 focus-visible:outline-main",
        "aria-invalid:border-accent aria-invalid:outline-accent",
        className,
      )}
      {...props}
    />
  );
}
