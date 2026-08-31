import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

/**
 * The one button this client has so far.
 *
 * No variant machinery: D28 keeps these components as our own source precisely
 * so that they can stay the size of the problem, and one button needs no
 * `class-variance-authority`. It arrives when there are variants to name.
 */
export function Button({
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        // min-h-11 is about 44px: the smallest target that can be hit reliably
        // with a thumb, which is how this application is used.
        "min-h-11 w-full rounded-lg bg-slate-900 px-4 font-medium text-white",
        "transition-colors hover:bg-slate-700",
        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900",
        "disabled:cursor-not-allowed disabled:opacity-60",
        className,
      )}
      {...props}
    />
  );
}
