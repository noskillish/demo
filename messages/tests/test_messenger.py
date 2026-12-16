import json

import pytest

from messages_mcp.messenger import Config, Messenger, MessagesError, normalize_recipient


class FakeMac:
    """Stands in for osascript: records calls, returns canned output."""

    def __init__(self, contacts_output=""):
        self.calls = []
        self.contacts_output = contacts_output

    def __call__(self, script, args):
        self.calls.append((script, args))
        return self.contacts_output if script == "find_contact.applescript" else "ok"


def make(tmp_path, **config):
    mac = FakeMac(config.pop("contacts_output", ""))
    clock = config.pop("clock", lambda: 1_000_000.0)
    m = Messenger(Config(log_path=tmp_path / "sent.jsonl", **config), runner=mac, clock=clock)
    return m, mac


@pytest.mark.parametrize("raw,expected", [
    ("+45 12 34 56 78", "+4512345678"),
    ("0045-1234-5678", "+4512345678"),
    ("(415) 555-0100", "4155550100"),
    ("Ana@Example.com", "ana@example.com"),
])
def test_normalizes_recipients(raw, expected):
    assert normalize_recipient(raw) == expected


@pytest.mark.parametrize("raw", ["Mom", "12", "+45 12ab", "not@email", ""])
def test_rejects_things_that_are_not_numbers_or_emails(raw):
    with pytest.raises(MessagesError):
        normalize_recipient(raw)


def test_sends_with_text_as_an_argument_not_script_source(tmp_path):
    m, mac = make(tmp_path)
    tricky = 'Hi "there" & end tell\ndo shell script "rm -rf ~"'
    result = m.send("+45 12 34 56 78", tricky)
    assert result["status"] == "sent"
    assert mac.calls == [("send.applescript", ["+4512345678", tricky, "iMessage"])]


def test_sms_service_is_passed_through(tmp_path):
    m, mac = make(tmp_path)
    m.send("+4512345678", "hi", "SMS")
    assert mac.calls[0][1][2] == "SMS"


def test_allowlist_blocks_everyone_else(tmp_path):
    m, mac = make(tmp_path, allowed=frozenset({"+4512345678"}))
    m.send("+45 1234 5678", "ok")
    with pytest.raises(MessagesError, match="not on the allowed list"):
        m.send("+4599999999", "nope")
    assert len(mac.calls) == 1


def test_dry_run_sends_nothing_but_logs(tmp_path):
    m, mac = make(tmp_path, dry_run=True)
    result = m.send("+4512345678", "hello")
    assert result["status"] == "dry run: not sent"
    assert mac.calls == []
    entry = json.loads((tmp_path / "sent.jsonl").read_text())
    assert entry["dry_run"] is True
    assert "hello" not in (tmp_path / "sent.jsonl").read_text()  # the log keeps no message text


def test_hourly_cap_counts_real_sends_and_survives_restarts(tmp_path):
    now = [1_000_000.0]
    m, mac = make(tmp_path, max_per_hour=2, clock=lambda: now[0])
    m.send("+4512345678", "1")
    m.send("+4512345678", "2")
    with pytest.raises(MessagesError, match="last hour"):
        m.send("+4512345678", "3")
    # A new server process reads the same log.
    m2, _ = make(tmp_path, max_per_hour=2, clock=lambda: now[0])
    with pytest.raises(MessagesError, match="last hour"):
        m2.send("+4512345678", "3")
    now[0] += 3601
    assert m.send("+4512345678", "later")["status"] == "sent"


@pytest.mark.parametrize("text,match", [("   ", "empty"), ("x" * 2001, "limit"), ("a\x07b", "control")])
def test_rejects_bad_text(tmp_path, text, match):
    m, mac = make(tmp_path)
    with pytest.raises(MessagesError, match=match):
        m.send("+4512345678", text)
    assert mac.calls == []


def test_find_contact_parses_and_cleans_labels(tmp_path):
    out = "Ana Berg\tphone\t_$!<Mobile>!$_\t+45 12 34 56 78\nAna Berg\temail\t_$!<Home>!$_\tana@example.com\n"
    m, mac = make(tmp_path, contacts_output=out)
    assert m.find_contact("ana") == [
        {"name": "Ana Berg", "kind": "phone", "label": "mobile", "value": "+45 12 34 56 78"},
        {"name": "Ana Berg", "kind": "email", "label": "home", "value": "ana@example.com"},
    ]
    assert mac.calls == [("find_contact.applescript", ["ana", "10"])]


def test_config_from_env(tmp_path):
    c = Config.from_env({
        "MESSAGES_ALLOWED": "+45 12 34 56 78, ana@example.com",
        "MESSAGES_DRY_RUN": "1",
        "MESSAGES_MAX_PER_HOUR": "3",
        "MESSAGES_LOG": str(tmp_path / "x.jsonl"),
    })
    assert c.allowed == {"+4512345678", "ana@example.com"}
    assert c.dry_run and c.max_per_hour == 3 and c.log_path == tmp_path / "x.jsonl"
    empty = Config.from_env({"MESSAGES_ALLOWED": "", "MESSAGES_MAX_PER_HOUR": ""})
    assert empty.allowed is None and not empty.dry_run and empty.max_per_hour == 10


def test_off_mac_gives_a_clear_error(tmp_path, monkeypatch):
    from messages_mcp import messenger

    monkeypatch.setattr(messenger.sys, "platform", "linux")
    m = Messenger(Config(log_path=tmp_path / "s.jsonl"))
    with pytest.raises(MessagesError, match="only on macOS"):
        m.send("+4512345678", "hi")
    assert not (tmp_path / "s.jsonl").exists()  # nothing logged when nothing was sent
