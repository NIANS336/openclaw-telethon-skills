---
name: telethon-account
description: Reuse an existing Telethon .session or StringSession to inspect a Telegram account without re-login. Use when the user wants to check whether the account is online, list dialogs/groups/channels, inspect recent chats, or export recent messages from the already-authorized account.
---

Use the shared Telethon runtime in `../telethon-common`.

## Workflow

1. Ensure the shared runtime is configured:
   - `telethon-common/secrets/config.json`
   - `telethon-common/secrets/session/<session_name>.session` or a valid `session_str`
2. Start or reuse the daemon:
   - `.venv/bin/python telethon-common/scripts/telethon_ctl.py start`
3. Run one of these commands:
   - Check login: `.venv/bin/python telethon-common/scripts/telethon_ctl.py ping`
   - List dialogs: `.venv/bin/python telethon-common/scripts/telethon_ctl.py dialogs 100`
   - List groups/channels: `.venv/bin/python telethon-common/scripts/telethon_ctl.py groups 100`
   - Export recent messages: `.venv/bin/python telethon-common/scripts/telethon_ctl.py messages <peer> 20`
4. Return concise results. Do not send messages from this skill.

## Notes

- Reuse the same daemon and session; do not create a fresh login flow unless the existing session is invalid.
- Prefer `groups` when the user asks for 群 / 频道.
- For message export, accept username, numeric id, or `https://t.me/...`.
