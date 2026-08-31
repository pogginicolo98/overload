import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Join class names, letting a later Tailwind class win over an earlier one.
 *
 * Without the merge, `cn("p-2", "p-4")` emits both and which one applies
 * depends on the order Tailwind happened to generate them in — so a component
 * could not be overridden by its caller in any reliable way.
 */
export function cn(...classes: ClassValue[]): string {
  return twMerge(clsx(classes));
}
