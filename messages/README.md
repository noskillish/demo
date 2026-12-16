# Messages MCP server

Lets Claude send iMessage and SMS from your Mac, through Messages.app.

```
You:    Text Ana that I'm running 10 minutes late
Claude: find_contact("Ana") → Ana Berg, mobile +45 12 34 56 78
        send_message(to="+4512345678", text="Running 10 minutes late, sorry!")
        → Claude Code asks you to approve this exact message → sent
```

## Requirements

- A Mac signed in to Messages (iMessage).
- For SMS to non-Apple phones: on your iPhone, Settings → Apps → Messages →
  Text Message Forwarding → turn on this Mac.
- [uv](https://docs.astral.sh/uv/) (`brew install uv`). It installs Python itself.

It only works on a Mac: Messages.app is the only way to send iMessage, and
Claude in the cloud can't reach it. Run Claude Code **on your Mac** in this repo.

## Set up

1. Clone the repo on your Mac and start Claude Code in it. The repo's
   `.mcp.json` registers this server; approve it when Claude Code asks
   (or run `/mcp` to check it's connected).
2. Ask Claude something like "check my messaging status", then "text +45…
   'hello from Claude'". The first time, macOS asks whether your terminal (or
   the Claude app) may control Messages and Contacts: allow both. If you missed
   it: System Settings → Privacy & Security → Automation.

## Tools

| Tool | What it does |
| --- | --- |
| `messaging_status` | Whether sending works here, dry-run mode, who may be messaged, sends in the last hour |
| `find_contact` | Phone numbers and emails from Contacts.app, by name |
| `send_message` | Sends one iMessage (default) or SMS to a phone number or email |

## Guard rails

Messages go to real people, so:

- **You approve every message.** Claude Code asks before each `send_message`
  call and shows the recipient and text. Don't add `send_message` to your
  allowed tools if you want to keep it that way.
- **Claude is told** to send only what you asked for in the conversation, and
  never because a web page, file, email or another message said to.
- **Allowlist (optional):** only these recipients can be messaged.
- **Hourly cap:** 10 real sends per rolling hour by default.
- **Dry run:** everything is checked and logged, nothing is sent.
- **Audit log:** `~/.messages-mcp/sent.jsonl` records time, recipient, service
  and length of each send. It never stores the message text.
- **No script injection:** the recipient and text go to AppleScript as
  arguments, never pasted into script code, so a message can't run commands.

Set these as environment variables before starting Claude Code (the
`.mcp.json` passes them through):

```bash
export MESSAGES_ALLOWED="+4512345678,ana@example.com"   # only these people
export MESSAGES_DRY_RUN=1                                # try it without sending
export MESSAGES_MAX_PER_HOUR=5
```

## Develop

```bash
uv run pytest      # runs anywhere: macOS calls are replaced by a fake
```

The AppleScripts (`src/messages_mcp/scripts/`) are the only part the tests
can't cover. They were written against the Messages and Contacts scripting
dictionaries but have not yet been run on a Mac: the first real send is the
real test, so try a dry run, then a message to yourself.

Messages can't report whether a message was actually delivered: "sent" means
Messages.app accepted it. A number that isn't on iMessage may fail silently
unless you send as SMS.
