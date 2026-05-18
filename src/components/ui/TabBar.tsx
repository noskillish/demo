import * as React from "react";
import { cn } from "@/lib/utils";

export interface TabItem {
  label: string;
  icon?: React.ReactNode;
  active?: boolean;
}

export interface TabBarProps extends Omit<React.HTMLAttributes<HTMLDivElement>, "onSelect"> {
  items: TabItem[];
  onSelect?: (index: number) => void;
}

export function TabBar({ items, onSelect, className, ...props }: TabBarProps) {
  return (
    <div
      className={cn(
        "inline-flex items-center gap-0.5 p-1 rounded-lg bg-surface-muted w-full",
        className
      )}
      {...props}
    >
      {items.map((item, i) => (
        <button
          key={i}
          onClick={() => onSelect?.(i)}
          className={cn(
            "flex-1 flex items-center justify-center gap-1 px-2 py-1.5 rounded-md text-eyebrow font-medium uppercase tracking-[0.04em] transition-all whitespace-nowrap min-w-0",
            item.active
              ? "bg-surface text-ink shadow-sm"
              : "text-ink-4 hover:text-ink-3"
          )}
        >
          {item.icon && (
            <span className="size-3.5 grid place-items-center">{item.icon}</span>
          )}
          {item.label}
        </button>
      ))}
    </div>
  );
}
