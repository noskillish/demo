import { useRef, useState } from "react";
import { Loader2, Plus, Scissors, Trash2, Upload } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { DataBadge } from "@/components/ui/DataBadge";
import { cn } from "@/lib/utils";
import { api, formatTime, type Track } from "./api";

interface Props {
  tracks: Track[];
  selectedId: string | null;
  stemsAvailable: boolean;
  onSelect: (id: string) => void;
  onChange: () => void;
}

export function TrackList({ tracks, selectedId, stemsAvailable, onSelect, onChange }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [pending, setPending] = useState<string[]>([]);
  const [busy, setBusy] = useState<Record<string, boolean>>({});
  const [error, setError] = useState<string | null>(null);

  async function upload(files: FileList | null) {
    if (!files?.length) return;
    setError(null);
    const list = Array.from(files);
    setPending(list.map((f) => f.name));
    for (const file of list) {
      try {
        await api.upload(file);
      } catch (e) {
        setError(`${file.name}: ${(e as Error).message}`);
      }
      setPending((p) => p.filter((n) => n !== file.name));
      onChange();
    }
    if (input.current) input.current.value = "";
  }

  async function run(id: string, action: () => Promise<unknown>) {
    setBusy((b) => ({ ...b, [id]: true }));
    setError(null);
    try {
      await action();
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy((b) => ({ ...b, [id]: false }));
    onChange();
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-h2 font-semibold">Library</h2>
        <Button size="sm" onClick={() => input.current?.click()}>
          <Plus /> Add songs
        </Button>
        <input
          ref={input}
          type="file"
          accept="audio/*"
          multiple
          hidden
          onChange={(e) => upload(e.target.files)}
        />
      </div>

      {error && <p className="text-small text-danger">{error}</p>}

      {tracks.length === 0 && pending.length === 0 && (
        <button
          onClick={() => input.current?.click()}
          className="flex flex-col items-center gap-3 rounded-lg border border-dashed border-line-strong py-14 text-ink-3 hover:bg-surface-muted transition-colors"
        >
          <Upload className="size-5" />
          <span className="text-body">Add a few songs you own to get started</span>
          <span className="text-small text-ink-4">MP3, WAV, FLAC, M4A, OGG</span>
        </button>
      )}

      <ul className="flex flex-col gap-1">
        {tracks.map((t) => (
          <li key={t.id}>
            <div
              role="button"
              tabIndex={0}
              onClick={() => onSelect(t.id)}
              onKeyDown={(e) => e.key === "Enter" && onSelect(t.id)}
              className={cn(
                "group grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 rounded-md px-4 py-3 cursor-pointer transition-colors",
                t.id === selectedId ? "bg-ink text-canvas" : "hover:bg-surface-muted"
              )}
            >
              <div className="min-w-0">
                <div className="truncate font-medium">{t.title}</div>
                <div className="mt-1 flex flex-wrap items-center gap-1.5">
                  <DataBadge>{t.bpm.toFixed(1)} BPM</DataBadge>
                  <DataBadge>
                    {t.key} · {t.camelot}
                  </DataBadge>
                  <DataBadge variant="ghost" className={t.id === selectedId ? "text-ink-5" : ""}>
                    {formatTime(t.duration)}
                  </DataBadge>
                  {Object.keys(t.stems).length > 0 && <Badge variant="success">Stems</Badge>}
                </div>
              </div>
              <div className="flex items-center gap-1">
                {stemsAvailable && Object.keys(t.stems).length === 0 && (
                  <IconAction
                    label="Split into stems"
                    busy={busy[t.id]}
                    onClick={() => run(t.id, () => api.separate(t.id))}
                  >
                    <Scissors />
                  </IconAction>
                )}
                <IconAction label="Remove" onClick={() => run(t.id, () => api.remove(t.id))}>
                  <Trash2 />
                </IconAction>
              </div>
              <EnergyStrip energy={t.bar_energy} inverted={t.id === selectedId} />
            </div>
          </li>
        ))}
        {pending.map((name) => (
          <li key={name} className="flex items-center gap-3 rounded-md px-4 py-3 text-ink-3">
            <Loader2 className="size-4 animate-spin" />
            <span className="truncate">Analysing {name}…</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function IconAction({
  label,
  busy,
  onClick,
  children,
}: {
  label: string;
  busy?: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      aria-label={label}
      title={label}
      disabled={busy}
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
      className="grid size-8 place-items-center rounded-pill opacity-0 group-hover:opacity-100 focus-visible:opacity-100 hover:bg-ink-3/20 disabled:opacity-100 [&_svg]:size-4"
    >
      {busy ? <Loader2 className="animate-spin" /> : children}
    </button>
  );
}

/** One thin bar per musical bar: shows where a song builds, drops and breaks down. */
export function EnergyStrip({ energy, inverted }: { energy: number[]; inverted?: boolean }) {
  return (
    <div className="col-span-2 flex h-5 items-end gap-px" aria-hidden>
      {energy.map((e, i) => (
        <div
          key={i}
          className={cn("flex-1 rounded-[1px]", inverted ? "bg-canvas/50" : "bg-ink-5")}
          style={{ height: `${Math.max(8, e * 100)}%` }}
        />
      ))}
    </div>
  );
}
