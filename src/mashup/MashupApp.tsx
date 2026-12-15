import { useCallback, useEffect, useState } from "react";
import { AudioLines } from "lucide-react";
import { Card, Eyebrow } from "@/components/ui/Card";
import { cn } from "@/lib/utils";
import { api, type Health, type Track } from "./api";
import { TrackList } from "./TrackList";
import { MatchList } from "./MatchList";

export default function MashupApp() {
  const [health, setHealth] = useState<Health | "offline" | null>(null);
  const [tracks, setTracks] = useState<Track[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [h, t] = await Promise.all([api.health(), api.tracks()]);
      setHealth(h);
      setTracks(t);
      setSelectedId((id) => (id && t.some((x) => x.id === id) ? id : (t[0]?.id ?? null)));
    } catch {
      setHealth("offline");
    }
  }, []);

  useEffect(() => {
    // Initial load from the engine; refresh() sets state once the requests resolve.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void refresh();
  }, [refresh]);

  // While the engine is down, keep checking so the page recovers on its own.
  useEffect(() => {
    if (health !== "offline") return;
    const timer = setInterval(refresh, 3000);
    return () => clearInterval(timer);
  }, [health, refresh]);

  const selected = tracks.find((t) => t.id === selectedId) ?? null;
  const online = health !== null && health !== "offline";

  return (
    <div className="min-h-screen bg-canvas text-ink font-sans">
      <header className="sticky top-0 z-20 border-b border-line bg-canvas/85 backdrop-blur">
        <div className="mx-auto flex max-w-[1440px] items-center justify-between px-6 py-5 md:px-10">
          <a href="#/" className="flex items-center gap-2 text-h2 font-semibold tracking-tight">
            <AudioLines className="size-5" /> Mashup
          </a>
          <nav className="flex items-center gap-6 text-small">
            <EngineStatus health={health} />
            <a href="#/design-system" className="text-ink-3 hover:text-ink">
              Design system
            </a>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-[1440px] px-6 py-12 md:px-10 md:py-16">
        <section className="mb-12">
          <Eyebrow>Mashup creator</Eyebrow>
          <h1 className="mt-4 max-w-[30ch] text-display-lg font-semibold tracking-tight">
            Find songs that fit. <span className="text-ink-4">Then put one's vocal over the other's beat.</span>
          </h1>
        </section>

        {health === "offline" && <EngineOffline />}

        {online && (
          <div className="grid gap-8 md:grid-cols-12">
            <Card className="p-5 md:col-span-5 self-start">
              <TrackList
                tracks={tracks}
                selectedId={selectedId}
                stemsAvailable={health.stems}
                onSelect={setSelectedId}
                onChange={refresh}
              />
            </Card>
            <div className="md:col-span-7">
              {selected ? (
                <MatchList track={selected} tracks={tracks} />
              ) : (
                <p className="pt-2 text-ink-3">Add songs to your library, then pick one to see what it mashes up with.</p>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function EngineStatus({ health }: { health: Health | "offline" | null }) {
  const online = health !== null && health !== "offline";
  const label = health === null ? "Connecting…" : online ? (health.stems ? "Engine · stems on" : "Engine · blend only") : "Engine offline";
  return (
    <span className="flex items-center gap-2 text-ink-3">
      <span className={cn("size-2 rounded-pill", online ? "bg-success" : health === null ? "bg-ink-5" : "bg-danger")} />
      {label}
    </span>
  );
}

function EngineOffline() {
  return (
    <Card tone="muted" className="max-w-2xl p-6">
      <h2 className="text-h2 font-semibold">Start the engine</h2>
      <p className="mt-2 text-ink-3">
        The analysis and mixing run in a local Python service. Start it in a second terminal and this page connects
        automatically:
      </p>
      <pre className="mt-4 rounded-md bg-ink p-4 font-mono text-small text-canvas">npm run engine</pre>
      <p className="mt-3 text-small text-ink-4">First time? See engine/README.md for setup.</p>
    </Card>
  );
}
