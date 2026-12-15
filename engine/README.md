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

## Known limits and next steps

- **Alignment** lines up the first bar of each song. Next: match sections
  (put A's chorus over B's drop) using the per-bar energy and chroma.
- **Tempo** is treated as constant. Live recordings that drift need a
  beat-by-beat warp.
- **Time signature** is assumed 4/4.
- **Heavy work runs inside the request.** Fine on one machine with a few
  songs; stem separation (about a minute per song on a CPU) wants a job queue.
- **Arrangement editor**: a timeline for choosing sections, nudging timing and
  per-stem levels.
