import { useEffect, useState } from "react";
import { AlertTriangle, Check, Download, Loader2, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DataBadge } from "@/components/ui/DataBadge";
import { TabBar } from "@/components/ui/TabBar";
import { cn } from "@/lib/utils";
import { api, formatTime, type Mashup, type Match, type Role, type Track } from "./api";

interface Props {
  track: Track;
  tracks: Track[];
}

type RenderState = { status: "rendering" } | { status: "done"; mashup: Mashup; version: number } | { status: "error"; message: string };

export function MatchList({ track, tracks }: Props) {
  const [role, setRole] = useState<Role>("vocal");
  const [matches, setMatches] = useState<Match[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [renders, setRenders] = useState<Record<string, RenderState>>({});

  useEffect(() => {
    let cancelled = false;
    setMatches(null);
    setError(null);
    api
      .matches(track.id, role)
      .then((m) => !cancelled && setMatches(m))
      .catch((e) => !cancelled && setError((e as Error).message));
    return () => {
      cancelled = true;
    };
  }, [track.id, role, tracks.length]);

  const byId = Object.fromEntries(tracks.map((t) => [t.id, t]));

  async function render(match: Match) {
    const key = `${match.plan.vocal_id}-${match.plan.instrumental_id}`;
    setRenders((r) => ({ ...r, [key]: { status: "rendering" } }));
    try {
      const mashup = await api.makeMashup(match.plan.vocal_id, match.plan.instrumental_id);
      setRenders((r) => ({ ...r, [key]: { status: "done", mashup, version: Date.now() } }));
    } catch (e) {
      setRenders((r) => ({ ...r, [key]: { status: "error", message: (e as Error).message } }));
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <span className="text-eyebrow font-medium uppercase tracking-[0.08em] text-ink-4">Best partners for</span>
          <h2 className="mt-1 truncate text-h1 font-semibold tracking-tight">{track.title}</h2>
        </div>
        <TabBar
          className="w-[380px] max-w-full"
          items={[
            { label: "Use its vocal", active: role === "vocal" },
            { label: "Use its instrumental", active: role === "instrumental" },
          ]}
          onSelect={(i) => setRole(i === 0 ? "vocal" : "instrumental")}
        />
      </div>

      {error && <p className="text-small text-danger">{error}</p>}
      {!matches && !error && (
        <div className="flex items-center gap-2 text-ink-3">
          <Loader2 className="size-4 animate-spin" /> Scoring…
        </div>
      )}
      {matches?.length === 0 && (
        <p className="text-ink-3">Add at least one more song to see what fits with this one.</p>
      )}

      {matches?.map((m) => {
        const other = byId[m.id];
        if (!other) return null;
        const vocal = byId[m.plan.vocal_id];
        const inst = byId[m.plan.instrumental_id];
        const key = `${m.plan.vocal_id}-${m.plan.instrumental_id}`;
        const state = renders[key];
        return (
          <Card key={m.id} className="p-5">
            <div className="flex items-start gap-5">
              <Score value={m.score} />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="truncate text-h3 font-semibold">{other.title}</span>
                  <DataBadge>{other.bpm.toFixed(1)} BPM</DataBadge>
                  <DataBadge>
                    {other.key} · {other.camelot}
                  </DataBadge>
                </div>
                <p className="mt-1 text-small text-ink-3">
                  Vocal from <b className="font-medium text-ink">{vocal?.title}</b> over the instrumental of{" "}
                  <b className="font-medium text-ink">{inst?.title}</b>
                </p>
                <ul className="mt-3 flex flex-col gap-1 text-small">
                  {m.reasons.map((r) => (
                    <li key={r} className="flex items-start gap-2">
                      <Check className="mt-0.5 size-3.5 shrink-0 text-success" /> {r}
                    </li>
                  ))}
                  {m.warnings.map((w) => (
                    <li key={w} className="flex items-start gap-2 text-warning">
                      <AlertTriangle className="mt-0.5 size-3.5 shrink-0" /> {w}
                    </li>
                  ))}
                </ul>
              </div>
              <Button
                size="sm"
                variant={state?.status === "done" ? "outline" : "primary"}
                disabled={state?.status === "rendering"}
                onClick={() => render(m)}
              >
                {state?.status === "rendering" ? <Loader2 className="animate-spin" /> : <Sparkles />}
                {state?.status === "rendering" ? "Mixing…" : state?.status === "done" ? "Remix" : "Make mashup"}
              </Button>
            </div>
            {state?.status === "error" && <p className="mt-4 text-small text-danger">{state.message}</p>}
            {state?.status === "done" && <Player mashup={state.mashup} version={state.version} />}
          </Card>
        );
      })}
    </div>
  );
}

function Score({ value }: { value: number }) {
  const tone = value >= 75 ? "text-success" : value >= 50 ? "text-ink" : "text-ink-4";
  return (
    <div className="flex w-14 shrink-0 flex-col items-center">
      <span className={cn("font-mono text-h1 font-medium tabular-nums leading-none", tone)}>{Math.round(value)}</span>
      <span className="mt-1 text-eyebrow uppercase tracking-[0.08em] text-ink-4">match</span>
    </div>
  );
}

function Player({ mashup, version }: { mashup: Mashup; version: number }) {
  // Query string busts the browser cache after a re-render of the same pair.
  const src = `${mashup.audio_url}?v=${version}`;
  return (
    <div className="mt-5 flex flex-col gap-3 rounded-md bg-surface-muted p-4">
      <audio controls src={src} className="w-full" />
      <div className="flex flex-wrap items-center gap-2 text-small text-ink-3">
        <Badge variant={mashup.mode === "stems" ? "success" : "outline"}>
          {mashup.mode === "stems" ? "Clean vocal" : "Blend mode"}
        </Badge>
        <DataBadge>{mashup.plan.target_bpm.toFixed(1)} BPM</DataBadge>
        <DataBadge>{mashup.plan.semitones > 0 ? "+" : ""}{mashup.plan.semitones} st</DataBadge>
        <DataBadge>{formatTime(mashup.duration)}</DataBadge>
        <a href={mashup.audio_url} download={`${mashup.id}.wav`} className="ml-auto inline-flex items-center gap-1 hover:text-ink">
          <Download className="size-3.5" /> WAV
        </a>
      </div>
      {mashup.mode === "blend" && (
        <p className="text-small text-ink-4">
          Full mixes layered, because these songs aren't split into stems. Split both songs to put a clean vocal over a
          clean instrumental.
        </p>
      )}
    </div>
  );
}
