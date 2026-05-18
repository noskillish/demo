import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

const twMerge = extendTailwindMerge({
  extend: {
    classGroups: {
      "font-size": [
        "text-display-2xl",
        "text-display-xl",
        "text-display-lg",
        "text-h1",
        "text-h2",
        "text-h3",
        "text-body",
        "text-small",
        "text-eyebrow",
      ],
    },
  },
});

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
