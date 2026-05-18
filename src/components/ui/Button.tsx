import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap font-medium transition-colors disabled:pointer-events-none disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-canvas [&_svg]:size-4 [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        primary:
          "bg-ink text-canvas hover:bg-ink-2",
        inverse:
          "bg-canvas text-ink hover:bg-surface-muted",
        outline:
          "border border-line-strong bg-transparent text-ink hover:bg-surface-muted",
        ghost:
          "bg-transparent text-ink hover:bg-surface-muted",
        link:
          "bg-transparent text-ink underline-offset-4 hover:underline px-0",
        chip:
          "bg-surface-muted text-ink hover:bg-surface-sunken",
        chipActive:
          "bg-ink text-canvas hover:bg-ink-2",
      },
      size: {
        sm: "h-8 px-3 text-small rounded-pill",
        md: "h-10 px-4 text-body rounded-pill",
        lg: "h-12 px-6 text-body rounded-pill",
        icon: "h-10 w-10 rounded-pill",
        square: "h-10 px-5 text-body rounded-md",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        ref={ref}
        className={cn(buttonVariants({ variant, size }), className)}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";

export { buttonVariants };
