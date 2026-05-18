import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-xs px-2 py-0.5 text-eyebrow font-medium uppercase tracking-[0.08em]",
  {
    variants: {
      variant: {
        default: "bg-surface-muted text-ink-3",
        accent: "bg-accent text-canvas",
        ink: "bg-ink text-canvas",
        outline: "border border-line-strong text-ink-3",
        success: "bg-[color-mix(in_oklab,var(--color-success)_12%,white)] text-success",
      },
    },
    defaultVariants: { variant: "default" },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
