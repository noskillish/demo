"""Sending iMessage/SMS through Messages.app, with guard rails.

Everything that touches macOS goes through `run_osascript`, so the rules here
(who may be messaged, how often, dry runs) can be tested on any platform.

Guard rails, all configured with environment variables:
    MESSAGES_ALLOWED       comma-separated phone numbers/emails; when set,
                           nobody else can be messaged
    MESSAGES_DRY_RUN       "1" = check and log everything, send nothing
    MESSAGES_MAX_PER_HOUR  cap on real sends in any rolling hour (default 10)
    MESSAGES_LOG           audit log path (default ~/.messages-mcp/sent.jsonl)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

SCRIPTS = Path(__file__).parent / "scripts"
MAX_TEXT = 2000
Service = Literal["iMessage", "SMS"]

_PHONE_FORMATTING = re.compile(r"[\s\-().]")
_PHONE = re.compile(r"^\+?\d{6,15}$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class MessagesError(Exception):
    """A problem the person should hear about in plain words."""


Runner = Callable[[str, list[str]], str]


def run_osascript(script: str, args: list[str]) -> str:
    """Run one of the bundled AppleScripts with arguments (never as source)."""
    if sys.platform != "darwin":
        raise MessagesError(
            "Messages.app is only on macOS. Run this MCP server from Claude Code on your Mac."
        )
    result = subprocess.run(
        ["osascript", str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        err = result.stderr.strip()
        if "-1743" in err or "Not authorized" in err:
            raise MessagesError(
                "macOS blocked access. Open System Settings → Privacy & Security → Automation "
                "and allow your terminal (or the Claude app) to control Messages and Contacts."
            )
        if "-1728" in err or "Can’t get account" in err or "Can't get account" in err:
            raise MessagesError(
                "No matching Messages account. For iMessage, sign in to Messages on this Mac. "
                "For SMS, turn on Text Message Forwarding for this Mac on your iPhone "
                "(Settings → Apps → Messages → Text Message Forwarding)."
            )
        raise MessagesError(f"Messages.app reported an error: {err or 'unknown error'}")
    return result.stdout


def normalize_recipient(raw: str) -> str:
    """A phone number (formatting stripped, 00 → +) or an email address."""
    value = raw.strip()
    if "@" in value:
        if not _EMAIL.match(value):
            raise MessagesError(f"'{raw}' is not a valid email address.")
        return value.lower()
    phone = _PHONE_FORMATTING.sub("", value)
    if phone.startswith("00"):
        phone = "+" + phone[2:]
    if not _PHONE.match(phone):
        raise MessagesError(
            f"'{raw}' is not a phone number or email. To message someone by name, "
            "look them up with find_contact first."
        )
    return phone


@dataclass(frozen=True)
class Config:
    allowed: frozenset[str] | None = None
    dry_run: bool = False
    max_per_hour: int = 10
    log_path: Path = Path.home() / ".messages-mcp" / "sent.jsonl"

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "Config":
        env = dict(os.environ if env is None else env)
        raw_allowed = [x for x in env.get("MESSAGES_ALLOWED", "").split(",") if x.strip()]
        allowed = frozenset(normalize_recipient(x) for x in raw_allowed) or None
        return cls(
            allowed=allowed,
            dry_run=env.get("MESSAGES_DRY_RUN", "").strip().lower() in ("1", "true", "yes"),
            max_per_hour=int(env.get("MESSAGES_MAX_PER_HOUR", "") or 10),
            log_path=Path(env["MESSAGES_LOG"]).expanduser() if env.get("MESSAGES_LOG") else cls.log_path,
        )


class Messenger:
    def __init__(self, config: Config, runner: Runner = run_osascript, clock: Callable[[], float] = time.time):
        self.config = config
        self.run = runner
        self.clock = clock

    def status(self) -> dict:
        return {
            "platform_supported": sys.platform == "darwin",
            "dry_run": self.config.dry_run,
            "allowed_recipients": sorted(self.config.allowed) if self.config.allowed else "anyone",
            "max_per_hour": self.config.max_per_hour,
            "sent_in_last_hour": self._sent_in_last_hour(),
            "audit_log": str(self.config.log_path),
        }

    def send(self, to: str, text: str, service: Service = "iMessage") -> dict:
        recipient = normalize_recipient(to)
        body = text.strip()
        if not body:
            raise MessagesError("The message is empty.")
        if len(body) > MAX_TEXT:
            raise MessagesError(f"The message is {len(body)} characters; the limit is {MAX_TEXT}.")
        if _CONTROL.search(body):
            raise MessagesError("The message contains control characters.")
        if service not in ("iMessage", "SMS"):
            raise MessagesError("service must be 'iMessage' or 'SMS'.")
        if self.config.allowed is not None and recipient not in self.config.allowed:
            raise MessagesError(
                f"{recipient} is not on the allowed list (MESSAGES_ALLOWED). "
                "Add them there to message them."
            )
        if not self.config.dry_run and self._sent_in_last_hour() >= self.config.max_per_hour:
            raise MessagesError(
                f"Already sent {self.config.max_per_hour} messages in the last hour "
                "(MESSAGES_MAX_PER_HOUR). Try again later."
            )

        if not self.config.dry_run:
            self.run("send.applescript", [recipient, body, service])
        self._log(recipient, service, body)
        return {
            "status": "dry run: not sent" if self.config.dry_run else "sent",
            "to": recipient,
            "service": service,
            "characters": len(body),
        }

    def find_contact(self, query: str, limit: int = 10) -> list[dict]:
        q = query.strip()
        if len(q) < 2:
            raise MessagesError("Give at least two letters of the name.")
        out = self.run("find_contact.applescript", [q, str(max(1, min(limit, 25)))])
        results = []
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) != 4:
                continue
            name, kind, label, value = parts
            results.append({"name": name, "kind": kind, "label": _clean_label(label), "value": value})
        return results

    # Audit log: one JSON line per send (or dry run). It also drives the
    # hourly cap, so the cap survives restarts of the server.
    def _log(self, recipient: str, service: str, body: str) -> None:
        self.config.log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "time": round(self.clock(), 3),
            "to": recipient,
            "service": service,
            "characters": len(body),
            "dry_run": self.config.dry_run,
        }
        with open(self.config.log_path, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def _sent_in_last_hour(self) -> int:
        if not self.config.log_path.exists():
            return 0
        cutoff = self.clock() - 3600
        count = 0
        for line in self.config.log_path.read_text().splitlines():
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not entry.get("dry_run") and entry.get("time", 0) >= cutoff:
                count += 1
        return count


def _clean_label(label: str) -> str:
    """Contacts stores built-in labels like '_$!<Mobile>!$_'."""
    m = re.match(r"^_\$!<(.*)>!\$_$", label)
    return (m.group(1) if m else label).lower()
