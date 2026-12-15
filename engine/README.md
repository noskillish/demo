# Mashup engine

Python package that does the audio work: analysis, match scoring and rendering.
It runs as a command-line tool and as the HTTP API behind the web app.

```bash
uv sync                    # core install
uv sync --extra stems      # + Demucs stem separation (PyTorch, large)
uv run pytest              # tests generate their own synthetic songs
```

## Command line

```bash
uv run mashup add ~/Music/mashup-pool          # analyse files or whole folders
uv run mashup list
uv run mashup match <id>                       # best partners when <id> supplies the vocal
uv run mashup match <id> --as instrumental     # ... or the instrumental
uv run mashup make <vocal-id> <inst-id> -o out.wav
uv run mashup make <vocal-id> <inst-id> --seconds 30   # quick preview
uv run mashup serve                            # HTTP API on :8000
```

## Demo

```bash
uv run python scripts/make_demo.py      # writes demo/song_a.mp3, song_b.mp3, mashup.mp3
```

Synthesises two original songs with exact stems (the "vocal" is a formant
synthesiser singing vowels), then runs them through the engine end to end.

The library lives in `./library` (set `MASHUP_LIBRARY` or `--library` to move it).
Track ids are content hashes, so adding the same file twice costs nothing.

## Modules

| Module | Job |
| --- | --- |
| `analysis.py` | Tempo, beats, bar starts, key, loudness, energy per bar (librosa) |
| `keys.py` | Key detection (Krumhansl-Schmuckler), Camelot wheel, best pitch shift |
| `compat.py` | Scores a vocal/instrumental pair and produces the plan to fit them |
| `stems.py` | Demucs wrapper and vocal-presence measure (optional) |
| `render.py` | Stretch, shift, align, mix, write WAV (Rubber Band, librosa fallback) |
| `library.py` | On-disk track store and the operations above |
| `api.py`, `cli.py` | FastAPI app and command line |

## How the hard parts work

- **Tempo:** the beat tracker's reading is checked against every tempo from
  55 to 200 BPM, scored by how well beats and bars explain the drum hits. That
  catches syncopated grooves (a 3-3-2 kick pattern) read as 4/3 of the tempo.
- **Meeting in the middle:** small tempo gaps (≤4%) stretch only the vocal;
  bigger ones move both tracks halfway, so each change stays smaller.
- **Choosing the section:** with stems, the vocal section that goes over the
  instrumental is the 4-bar-aligned stretch with the most singing.
- **Drum lock:** with stems, the vocal song's own drum stem gets the same
  processing as its vocal and is nudged (under a beat) to line up with the
  instrumental's drums. Beat grids that sit on the off-beat get corrected.

## Known limits and next steps

- **Harmony is judged by key labels.** On real songs the key detector can be
  unsure, and a bassline can borrow notes outside the key. Next: compare the
  actual vocal and bass notes over time and pick the pitch shift that clashes
  least.
- **Bars are matched, phrases are not.** The engine knows where bars start,
  not which bar begins a chord cycle, so a section can land a bar or two off
  the other song's progression.
- **Tempo is treated as constant** within the chosen section. Live recordings
  that drift need a beat-by-beat warp (Rubber Band supports time maps).
- **Time signature** is assumed 4/4.
- **Heavy work runs inside the request.** Fine on one machine with a few
  songs; stem separation (about two minutes per song on a CPU) wants a job queue.
- **Arrangement editor**: a timeline for choosing sections, nudging timing and
  per-stem levels.
