import * as RadixLabel from "@radix-ui/react-label";
import type { ComponentProps } from "react";

import { cn } from "@/lib/cn";

/**
 * On Radix rather than a plain `<label>`, which is the one part of a label worth
 * not writing: it wires `htmlFor` to the control it wraps, and makes a click on
 * the text focus the control even when the two are not nested. That is the kind
 * of thing D28 keeps Radix for.
 */
export function Label({ className, ...props }: ComponentProps<typeof RadixLabel.Root>) {
  return (
    <RadixLabel.Root
      className={cn("text-sm font-medium text-slate-700", className)}
      {...props}
    />
  );
}
