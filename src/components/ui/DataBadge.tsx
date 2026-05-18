import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const dataBadgeVariants = cva(
  "inline-flex items-center gap-1.5 font-mono tabular-nums",
  {
    variants: {
      variant: {
        default: "bg-surface-muted text-ink-3 rounded-xs px-2 py-0.5 text-eyebrow",
        ghost: "text-ink-4 text-small",
      },
    },
    defaultVariants: { variant: "default" },
  }
);

export interface DataBadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof dataBadgeVariants> {}

export function DataBadge({ className, variant, ...props }: DataBadgeProps) {
  return <span className={cn(dataBadgeVariants({ variant }), className)} {...props} />;
}
