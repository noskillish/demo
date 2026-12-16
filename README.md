# Mashup

Find songs that fit together, then put one song's vocal over another song's instrumental.

```
engine/    Python: analysis, match scoring, rendering, HTTP API
src/       React + Vite web app, built on the Directory design system
messages/  MCP server: lets Claude send iMessage/SMS from your Mac (see messages/README.md)
```

## Run it

You need Node 20+, [uv](https://docs.astral.sh/uv/), `ffmpeg`, and ideally
[Rubber Band](https://breakfastquay.com/rubberband/) for clean tempo and pitch changes
(`brew install rubberband` / `apt install rubberband-cli`).

```bash
npm install
npm run engine      # terminal 1: API on http://127.0.0.1:8000 (first run installs Python deps)
npm run dev         # terminal 2: web app on http://localhost:5173
```

Add a few songs you own, pick one, and the app ranks every other song by how well
it fits, with the reasons. Press **Make mashup** to render and play it.

For a clean vocal over a clean instrumental, switch on stem separation (pulls in
PyTorch, a large download):

```bash
cd engine && uv sync --extra stems
```

Then use the scissors button on each song. Without stems, mashups run in *blend
mode*: full mixes layered, with the vocal track thinned out.

## How it works

1. **Analyse** each song once: tempo, beat grid, bar starts, key (as a
   [Camelot](https://mixedinkey.com/camelot-wheel/) code), energy per bar, and
   optionally stems (vocals, drums, bass, other) with Demucs.
2. **Match**: score every pair on tempo (±8% is comfortable, half- and
   double-time count), key (same key or a wheel neighbour, after the smallest
   pitch shift), loudness, and vocal strength once stems exist.
3. **Render**: stretch and pitch-shift the vocal to the instrumental's tempo and
   key, line up the first bar starts, cut the vocal's low end, balance levels,
   fade and limit.

More in [engine/README.md](engine/README.md).

## Other pages

- `#/design-system`: the Directory design system showcase the UI is built on.

## Scripts

| Command | What it does |
| --- | --- |
| `npm run dev` | Web app with hot reload; `/api` is proxied to the engine |
| `npm run engine` | Engine API with auto-reload |
| `npm run engine:test` | Engine test suite |
| `npm run build` / `npm run lint` | Build or lint the web app |

## A note on rights

Making mashups for yourself from files you own is fine. Publishing or
distributing them needs permission from the rights holders of both songs.
