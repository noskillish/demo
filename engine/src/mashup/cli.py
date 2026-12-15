"""Command line: `mashup add`, `mashup match`, `mashup make`, `mashup serve`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analysis import analyze
from .library import AUDIO_EXTENSIONS, Library


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mashup", description="Find songs that fit and mash them up.")
    parser.add_argument("--library", type=Path, help="library folder (default: $MASHUP_LIBRARY or ./library)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("analyze", help="analyse files without adding them; print JSON")
    p.add_argument("files", nargs="+", type=Path)

    p = sub.add_parser("add", help="add files or folders to the library")
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--stems", action="store_true", help="also split into stems (needs the stems extra)")

    sub.add_parser("list", help="list tracks in the library")

    p = sub.add_parser("match", help="rank the best partners for a track")
    p.add_argument("track_id")
    p.add_argument("--as", dest="role", choices=["vocal", "instrumental"], default="vocal",
                   help="the role this track plays in the mashup (default: vocal)")
    p.add_argument("-n", type=int, default=10)

    p = sub.add_parser("make", help="render a mashup")
    p.add_argument("vocal_id", help="track that supplies the vocal")
    p.add_argument("instrumental_id", help="track that supplies the instrumental")
    p.add_argument("-o", "--out", type=Path, help="also copy the result here")
    p.add_argument("--seconds", type=float, help="only render this many seconds (quick preview)")

    p = sub.add_parser("serve", help="run the HTTP API for the web app")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--reload", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "analyze":
        for f in args.files:
            print(json.dumps(_summary(analyze(f)), indent=2))
        return 0

    if args.command == "serve":
        import os

        import uvicorn

        if args.library:
            os.environ["MASHUP_LIBRARY"] = str(args.library.resolve())
        uvicorn.run("mashup.server:app", host=args.host, port=args.port, reload=args.reload)
        return 0

    lib = Library(args.library)

    if args.command == "add":
        files = []
        for path in args.paths:
            files += sorted(f for f in path.rglob("*") if f.suffix.lower() in AUDIO_EXTENSIONS) if path.is_dir() else [path]
        for f in files:
            try:
                track_id, a = lib.add(f, separate=args.stems)
            except Exception as exc:
                print(f"  skipped {f.name}: {exc}", file=sys.stderr)
                continue
            print(f"{track_id}  {a.bpm:6.1f} BPM  {a.key:>4} ({a.camelot:>3})  {a.title}")
        return 0

    if args.command == "list":
        for track_id, a in lib.all().items():
            stems = "stems" if a.stems else "     "
            print(f"{track_id}  {a.bpm:6.1f} BPM  {a.key:>4} ({a.camelot:>3})  {stems}  {a.title}")
        return 0

    if args.command == "match":
        try:
            ranked = lib.matches(args.track_id, args.role)
        except KeyError:
            print(f"No track {args.track_id}", file=sys.stderr)
            return 1
        tracks = lib.all()
        for other_id, m in ranked[: args.n]:
            print(f"{m.score:5.1f}  {other_id}  {tracks[other_id].title}")
            for r in m.reasons:
                print(f"         + {r}")
            for w in m.warnings:
                print(f"         ! {w}")
        return 0

    if args.command == "make":
        try:
            mashup_id, report = lib.make_mashup(args.vocal_id, args.instrumental_id, args.seconds)
        except KeyError as exc:
            print(f"No track {exc}", file=sys.stderr)
            return 1
        path = lib.mashup_path(mashup_id)
        if args.out:
            import shutil

            shutil.copyfile(path, args.out)
            path = args.out
        print(f"Wrote {path}  ({report.mode} mode, {report.duration:.1f}s, "
              f"tempo x{report.plan.tempo_ratio}, {report.plan.semitones:+d} semitones)")
        return 0

    return 1


def _summary(a) -> dict:
    d = a.to_dict()
    d["beats"] = f"{len(a.beats)} beats"
    d["downbeats"] = a.downbeats[:4] + (["..."] if len(a.downbeats) > 4 else [])
    d["bar_energy"] = f"{len(a.bar_energy)} bars"
    return d


if __name__ == "__main__":
    raise SystemExit(main())
