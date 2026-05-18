import { cn } from "@/lib/utils";

type Props = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  active?: boolean;
};

export function Chip({ active, className, children, ...rest }: Props) {
  return (
    <button
      type="button"
      className={cn(
        "h-9 px-4 rounded-pill text-small font-medium transition-colors whitespace-nowrap",
        active
          ? "bg-ink text-canvas hover:bg-ink-2"
          : "bg-surface-muted text-ink hover:bg-surface-sunken",
        className
      )}
      {...rest}
    >
      {children}
    </button>
  );
}
