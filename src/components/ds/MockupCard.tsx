import { ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

type Props = {
  code: string;
  title: string;
  price?: string;
  imageBg: string;
  imageContent?: React.ReactNode;
  cta?: string;
  className?: string;
  imageClassName?: string;
};

export function MockupCard({
  code,
  title,
  price,
  imageBg,
  imageContent,
  cta,
  className,
  imageClassName,
}: Props) {
  return (
    <article
      className={cn(
        "group bg-surface rounded-lg overflow-hidden flex flex-col",
        className
      )}
    >
      <div
        className={cn(
          "relative aspect-[4/3] w-full overflow-hidden",
          imageClassName
        )}
        style={{ background: imageBg }}
      >
        {imageContent}
      </div>
      <div className="p-5 flex flex-col gap-1">
        <h3 className="text-h3 font-semibold tracking-tight">
          {code} <span className="text-ink-3 font-normal">— {title}</span>
        </h3>
        {price && <p className="text-small text-ink-3">From {price}</p>}
        {cta && (
          <div className="mt-4 flex items-center gap-2 text-small text-ink">
            <span>{cta}</span>
            <ArrowRight className="size-3.5" />
          </div>
        )}
        {!cta && (
          <ArrowRight className="size-3.5 text-ink mt-4 transition-transform group-hover:translate-x-0.5" />
        )}
      </div>
    </article>
  );
}
