import {
  Search,
  ShoppingBag,
  User,
  ArrowRight,
  ArrowDown,
  Plus,
  Check,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, Eyebrow } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { TabBar } from "@/components/ui/TabBar";
import { Chip } from "@/components/ds/Chip";
import { MockupCard } from "@/components/ds/MockupCard";

const taxonomy = {
  "By Type": ["All Mockups", "Bundles", "Collections", "Devices", "Humans", "Print", "Out of Home", "Free", "Video"],
  Devices: ["Phone", "Tablet", "Laptop", "Desktop", "Watch", "Car Touchscreen", "Display", "VR/AR"],
  Print: ["Book", "Business Card", "Magazine", "Billboard"],
  "Out of Home": ["Banner", "Poster", "Retail", "Screen and TV", "Signage", "Vehicle"],
};

export default function Showcase() {
  return (
    <div className="min-h-screen bg-canvas text-ink font-sans">
      {/* Top bar */}
      <header className="sticky top-0 z-20 bg-canvas/85 backdrop-blur border-b border-line">
        <div className="max-w-[1440px] mx-auto px-6 md:px-10 py-5 flex items-center justify-between">
          <a className="text-h2 font-semibold tracking-tight flex items-baseline gap-0.5">
            Directory
            <sup className="text-eyebrow text-ink-3 -top-2.5 relative">TM</sup>
          </a>
          <nav className="hidden md:flex items-center gap-8 text-small">
            <a className="hover:text-ink-3 transition-colors">All Mockups</a>
            <a className="hover:text-ink-3 transition-colors">Collections</a>
            <a className="hover:text-ink-3 transition-colors">Capsules</a>
            <a className="hover:text-ink-3 transition-colors">Bundles</a>
            <div className="flex items-center gap-4 pl-4 border-l border-line">
              <button aria-label="Account" className="hover:text-ink-3"><User className="size-[18px]" /></button>
              <button aria-label="Search" className="hover:text-ink-3"><Search className="size-[18px]" /></button>
              <button aria-label="Bag" className="hover:text-ink-3"><ShoppingBag className="size-[18px]" /></button>
            </div>
          </nav>
        </div>
      </header>

      <main className="max-w-[1440px] mx-auto px-6 md:px-10 py-12 md:py-20">
        {/* HERO */}
        <section className="grid md:grid-cols-12 gap-6 mb-20">
          <div className="md:col-span-9">
            <Eyebrow>Design System — Directory™</Eyebrow>
            <h1 className="mt-6 text-display-lg font-semibold tracking-tight max-w-[60ch]">
              <span className="text-ink">Mockups</span>{" "}
              <span className="text-ink-4">
                crafted to elevate your designs and help clients trust your creative vision.
              </span>
            </h1>
          </div>
          <div className="md:col-span-3 flex md:justify-end items-end">
            <Button size="lg" variant="primary" className="self-end">
              Explore Catalog <ArrowRight />
            </Button>
          </div>
        </section>

        {/* Chip filter rail */}
        <section className="mb-6 flex flex-wrap items-center gap-2">
          <Chip active>New — Venue</Chip>
          <Chip>New — Blanc 3</Chip>
          <Chip>Aluminium</Chip>
          <Chip>Blanc Wide</Chip>
          <Chip>Studio</Chip>
          <span className="ml-auto text-small text-ink-4 flex items-center gap-1.5">
            Our Highlights <ArrowDown className="size-3.5" />
          </span>
        </section>

        <Card className="mb-24 overflow-hidden p-0 aspect-[16/7]"
          style={{ background: "linear-gradient(180deg,#d9d6cf 0%,#c9c5bc 100%)" }}
        >
          <div className="h-full grid place-items-center text-ink-4 text-small">
            [ Hero image — Venue ]
          </div>
        </Card>

        {/* Explore intro */}
        <section className="mb-12 grid md:grid-cols-12 gap-10">
          <h2 className="md:col-span-4 text-display-lg font-semibold tracking-tight">Explore</h2>
          <p className="md:col-span-7 md:col-start-6 text-ink-3 text-h3 font-normal">
            Sophisticated mockups that make it easy for you to present your work. With just a few
            clicks, you can place your designs into beautiful and atmospheric contexts. Here are a
            few of our favorite mockups.
          </p>
        </section>

        {/* Feature tiles */}
        <section className="grid md:grid-cols-2 gap-6 mb-6">
          <FeatureTile label="Bundles" bg="linear-gradient(135deg,#c93b1e 0%,#7a1a08 100%)" />
          <FeatureTile label="Collections" bg="#0a0a0a" />
        </section>
        <section className="grid md:grid-cols-2 gap-6 mb-24">
          <FeatureTile label="Capsules" bg="linear-gradient(135deg,#d9c79a 0%,#a48a5f 100%)" />
          <FeatureTile label="Free" bg="linear-gradient(135deg,#ededeb 0%,#c5c4c0 100%)" labelTone="dark" />
        </section>

        {/* Product grid */}
        <section className="grid md:grid-cols-3 gap-6 mb-24">
          <MockupCard code="ST11" title="iPhone 15 Pro" price="€20,00" imageBg="linear-gradient(180deg,#194a3a 0%,#0d2a21 100%)" />
          <MockupCard
            code="HW08"
            title="Card + Device"
            price="€20,00"
            imageBg="#0a0a0a"
            cta="Explore"
            imageContent={
              <div className="absolute inset-0 grid place-items-center">
                <div className="w-[55%] aspect-[1.6/1] rounded-xl bg-gradient-to-br from-[#bfbfbb] to-[#85847f] shadow-lg" />
              </div>
            }
          />
          <MockupCard code="OT13" title="Office Front" price="€20,00" imageBg="#cfcdc7" />
          <MockupCard code="BL45" title="MacBook Air + Video" price="€30,00" imageBg="linear-gradient(135deg,#bdbcb6 0%,#8b8a86 100%)" />
          <MockupCard code="BL46" title="iPhone 17 Pro" price="€20,00" imageBg="#c1bfb9" />
          <MockupCard code="BL48" title="iPhone Air" price="€20,00" imageBg="#bcbab4" />
        </section>

        {/* Taxonomy */}
        <section className="mb-12">
          <h2 className="text-display-lg font-semibold tracking-tight mb-10">
            <span className="text-ink-4">Explore the entire </span>
            <span className="text-ink">Directory</span>
          </h2>
          <div className="grid md:grid-cols-4 gap-8">
            {Object.entries(taxonomy).map(([group, items]) => (
              <div key={group}>
                <span className="block mb-4 text-small text-ink-3">{group}</span>
                <div className="flex flex-wrap gap-2">
                  {items.map((item, i) => (
                    <Chip key={item} active={group === "By Type" && i === 0}>
                      {item}
                    </Chip>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* ============ DESIGN SYSTEM REFERENCE ============ */}
        <div className="mt-32 border-t border-line pt-20 space-y-24">
          <SystemSection eyebrow="01 — Foundations" title="Color">
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
              <Swatch name="canvas" hex="#ededeb" />
              <Swatch name="surface" hex="#ffffff" />
              <Swatch name="surface-muted" hex="#e3e2df" />
              <Swatch name="surface-sunken" hex="#d8d7d3" />
              <Swatch name="line" hex="#dcdbd6" />
              <Swatch name="ink" hex="#0a0a0a" dark />
              <Swatch name="ink-2" hex="#1f1f1f" dark />
              <Swatch name="ink-3" hex="#6b6b69" dark />
              <Swatch name="ink-4" hex="#9a9a98" />
              <Swatch name="ink-5" hex="#bdbdbb" />
              <Swatch name="accent" hex="#ff3b1f" dark />
              <Swatch name="success" hex="#1e7a4d" dark />
              <Swatch name="warning" hex="#c2710c" dark />
              <Swatch name="danger" hex="#c0271e" dark />
            </div>
          </SystemSection>

          <SystemSection eyebrow="02 — Foundations" title="Typography">
            <div className="space-y-8">
              <TypeRow label="display-xl / 64" sample="Mockups crafted." className="text-display-xl font-semibold tracking-tight" />
              <TypeRow label="display-lg / 44" sample="Explore the entire Directory" className="text-display-lg font-semibold tracking-tight" />
              <TypeRow label="h1 / 32" sample="Section heading" className="text-h1 font-semibold tracking-tight" />
              <TypeRow label="h2 / 22" sample="Subsection heading" className="text-h2 font-semibold tracking-tight" />
              <TypeRow label="h3 / 17" sample="Card title" className="text-h3 font-semibold tracking-tight" />
              <TypeRow label="body / 15" sample="Sophisticated mockups that make it easy to present your work." className="text-body" />
              <TypeRow label="small / 13" sample="From €20,00" className="text-small text-ink-3" />
              <TypeRow label="eyebrow / 11" sample="DESIGN SYSTEM" className="text-eyebrow uppercase tracking-[0.08em] text-ink-3" />
            </div>
          </SystemSection>

          <SystemSection eyebrow="03 — Foundations" title="Radius & Elevation">
            <div className="grid md:grid-cols-2 gap-8">
              <div>
                <Eyebrow className="block mb-4">Radius</Eyebrow>
                <div className="grid grid-cols-3 gap-3">
                  {[
                    ["xs", "rounded-xs"],
                    ["sm", "rounded-sm"],
                    ["md", "rounded-md"],
                    ["lg", "rounded-lg"],
                    ["xl", "rounded-xl"],
                    ["pill", "rounded-pill"],
                  ].map(([name, cls]) => (
                    <div key={name} className="flex flex-col gap-2">
                      <div className={`aspect-square bg-surface border border-line ${cls}`} />
                      <span className="text-small text-ink-3">{name}</span>
                    </div>
                  ))}
                </div>
              </div>
              <div>
                <Eyebrow className="block mb-4">Shadow</Eyebrow>
                <div className="grid grid-cols-3 gap-3">
                  {[
                    ["sm", "shadow-sm"],
                    ["md", "shadow-md"],
                    ["lg", "shadow-lg"],
                  ].map(([name, cls]) => (
                    <div key={name} className="flex flex-col gap-2">
                      <div className={`aspect-square bg-surface rounded-lg ${cls}`} />
                      <span className="text-small text-ink-3">{name}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </SystemSection>

          <SystemSection eyebrow="04 — Components" title="Buttons">
            <div className="space-y-6">
              <div className="flex flex-wrap items-center gap-3">
                <Button variant="primary">Primary <ArrowRight /></Button>
                <Button variant="outline">Outline</Button>
                <Button variant="ghost">Ghost</Button>
                <Button variant="link">Link</Button>
                <Button variant="inverse" className="bg-surface">Inverse</Button>
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <Button size="sm">Small</Button>
                <Button size="md">Medium</Button>
                <Button size="lg">Large</Button>
                <Button size="icon" variant="outline"><Plus /></Button>
                <Button size="square" variant="primary">Square</Button>
              </div>
            </div>
          </SystemSection>

          <SystemSection eyebrow="05 — Components" title="Chip / Filter pill">
            <p className="text-ink-3 mb-6 max-w-2xl">
              The pill is the workhorse of the Directory UI. Default uses the muted surface;
              active inverts to ink. Used in filter rails, taxonomy groups, and tag clouds.
            </p>
            <div className="flex flex-wrap gap-2">
              <Chip active>Active</Chip>
              <Chip>Default</Chip>
              <Chip>Aluminium</Chip>
              <Chip>Blanc Wide</Chip>
              <Chip>Studio</Chip>
              <Chip>Out of Home</Chip>
              <Chip>VR/AR</Chip>
            </div>
          </SystemSection>

          <SystemSection eyebrow="06 — Components" title="Badges">
            <div className="flex flex-wrap gap-2">
              <Badge>Default</Badge>
              <Badge variant="ink">Ink</Badge>
              <Badge variant="accent">New</Badge>
              <Badge variant="outline">Outline</Badge>
              <Badge variant="success"><Check className="size-3" /> In stock</Badge>
            </div>
          </SystemSection>

          <SystemSection eyebrow="07 — Components" title="Mockup card">
            <div className="grid md:grid-cols-3 gap-6">
              <MockupCard code="HW08" title="Card + Device" price="€20,00" imageBg="#0a0a0a" />
              <MockupCard code="ST11" title="iPhone 15 Pro" price="€20,00" imageBg="linear-gradient(180deg,#194a3a 0%,#0d2a21 100%)" cta="Explore" />
              <MockupCard code="OT13" title="Office Front" price="€20,00" imageBg="#cfcdc7" />
            </div>
          </SystemSection>

          <SystemSection eyebrow="08 — Components" title="Tab bar">
            <TabBar
              items={[
                { label: "All Mockups", active: true },
                { label: "Collections" },
                { label: "Capsules" },
                { label: "Bundles" },
              ]}
              className="max-w-md"
            />
          </SystemSection>

          <SystemSection eyebrow="09 — Layout" title="Spacing & Grid">
            <div className="grid grid-cols-12 gap-2">
              {Array.from({ length: 12 }).map((_, i) => (
                <div key={i} className="h-16 bg-surface-muted rounded-sm grid place-items-center text-eyebrow text-ink-4">
                  {i + 1}
                </div>
              ))}
            </div>
            <p className="text-small text-ink-3 mt-4">
              12-column grid · gutter 8px · max width 1440px · page padding 24px (mobile) / 40px (desktop).
            </p>
          </SystemSection>
        </div>
      </main>

      <footer className="border-t border-line mt-24 py-12">
        <div className="max-w-[1440px] mx-auto px-6 md:px-10 flex items-center justify-between text-small text-ink-3">
          <span>Directory™ — Design System</span>
          <span>v0.1 · 2026</span>
        </div>
      </footer>
    </div>
  );
}

function FeatureTile({ label, bg, labelTone }: { label: string; bg: string; labelTone?: "dark" }) {
  return (
    <div className="relative aspect-[16/9] rounded-lg overflow-hidden" style={{ background: bg }}>
      <div className="absolute inset-0 grid place-items-center">
        <span className={`text-display-lg font-semibold tracking-tight ${labelTone === "dark" ? "text-ink" : "text-canvas"}`}>
          {label}
        </span>
      </div>
    </div>
  );
}

function SystemSection({ eyebrow, title, children }: { eyebrow: string; title: string; children: React.ReactNode }) {
  return (
    <section className="grid md:grid-cols-12 gap-10">
      <div className="md:col-span-3">
        <Eyebrow>{eyebrow}</Eyebrow>
        <h3 className="mt-3 text-h1 font-semibold tracking-tight">{title}</h3>
      </div>
      <div className="md:col-span-9">{children}</div>
    </section>
  );
}

function Swatch({ name, hex, dark }: { name: string; hex: string; dark?: boolean }) {
  return (
    <div className="flex flex-col gap-2">
      <div
        className={`aspect-[5/4] rounded-md border border-line ${dark ? "text-canvas" : "text-ink"}`}
        style={{ background: hex }}
      />
      <div className="flex items-baseline justify-between">
        <span className="text-small font-medium">{name}</span>
        <span className="text-eyebrow text-ink-4 font-mono uppercase">{hex}</span>
      </div>
    </div>
  );
}

function TypeRow({ label, sample, className }: { label: string; sample: string; className: string }) {
  return (
    <div className="grid md:grid-cols-12 gap-4 items-baseline border-b border-line pb-6">
      <span className="md:col-span-3 text-eyebrow uppercase tracking-[0.08em] text-ink-4">{label}</span>
      <span className={`md:col-span-9 ${className}`}>{sample}</span>
    </div>
  );
}
