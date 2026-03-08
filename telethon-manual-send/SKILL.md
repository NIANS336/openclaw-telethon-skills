---
name: telethon-manual-send
description: Reuse an existing Telethon .session or StringSession to send one-off Telegram messages from an already-authorized account. Use when the user explicitly asks to use the small account / alternate account to send a message to a specific recipient with specific content. Require explicit target and exact message text each time. Do not use for bulk messaging, auto-posting, or auto-joining groups.
---

Use the shared Telethon runtime in `../telethon-common`.

## Workflow

1. Confirm the request contains both:
   - target (`@username`, numeric id, or `https://t.me/...`)
   - exact message text
2. Ensure the shared runtime is configured and running:
   - `skills/telethon-common/.venv/bin/python skills/telethon-common/scripts/telethon_ctl.py start`
3. Send exactly one message:
   - `skills/telethon-common/.venv/bin/python skills/telethon-common/scripts/telethon_ctl.py send <peer> <text>`
4. Report success or the exact error.

## Rules

- Reuse the same session and daemon; do not re-login unless the stored session is invalid.
- Never infer recipients or message text.
- Never use this skill for mass messaging, repeated outreach, or autonomous behavior.
