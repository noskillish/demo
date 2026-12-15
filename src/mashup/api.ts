/** Typed client for the mashup engine (engine/src/mashup/api.py). */

export interface Track {
  id: string;
  title: string;
  duration: number;
  bpm: number;
  beats: number[];
  downbeats: number[];
  key: string;
  key_tonic: number;
  key_mode: "major" | "minor";
  camelot: string;
  key_confidence: number;
  loudness_db: number;
  bar_energy: number[];
  vocal_presence: number | null;
  stems: Record<string, string>;
}

export interface MashupPlan {
  vocal_id: string;
  instrumental_id: string;
  target_bpm: number;
  tempo_ratio: number;
  inst_tempo_ratio: number;
  beat_multiplier: number;
  semitones: number;
  key_distance: number;
}

export interface Match {
  id: string;
  score: number;
  tempo_score: number;
  key_score: number;
  energy_score: number;
  vocal_score: number | null;
  reasons: string[];
  warnings: string[];
  plan: MashupPlan;
}

export interface Mashup {
  id: string;
  audio_url: string;
  mode: "stems" | "blend";
  stretch_engine: string;
  vocal_offset: number;
  vocal_start: number;
  drum_lock: number | null;
  duration: number;
  plan: MashupPlan;
}

export interface Health {
  ok: boolean;
  stems: boolean;
  rubberband: boolean;
  tracks: number;
}

export type Role = "vocal" | "instrumental";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* not JSON */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<Health>("/api/health"),
  tracks: () => request<Track[]>("/api/tracks"),
  upload: (file: File, separate = false) => {
    const body = new FormData();
    body.append("file", file);
    body.append("separate", String(separate));
    return request<Track>("/api/tracks", { method: "POST", body });
  },
  remove: (id: string) => request<{ ok: boolean }>(`/api/tracks/${id}`, { method: "DELETE" }),
  separate: (id: string) => request<Track>(`/api/tracks/${id}/stems`, { method: "POST" }),
  matches: (id: string, role: Role) => request<Match[]>(`/api/tracks/${id}/matches?role=${role}`),
  makeMashup: (vocalId: string, instrumentalId: string) =>
    request<Mashup>("/api/mashups", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ vocal_id: vocalId, instrumental_id: instrumentalId }),
    }),
  trackAudioUrl: (id: string) => `/api/tracks/${id}/audio`,
};

export function formatTime(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}
