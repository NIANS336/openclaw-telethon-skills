#!/usr/bin/env python3
import asyncio
import json
import os
import signal
import socket
import sys
import time
from pathlib import Path

from telethon import TelegramClient
from telethon.sessions import StringSession

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / 'secrets'
RUN = ROOT / 'run'
LOGS = ROOT / 'logs'
CONFIG_PATH = SECRETS / 'config.json'
SOCK_PATH = RUN / 'telethon.sock'
PID_PATH = RUN / 'telethon.pid'
STATUS_PATH = RUN / 'status.json'

RUN.mkdir(parents=True, exist_ok=True)
LOGS.mkdir(parents=True, exist_ok=True)


def load_config():
    data = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
    api_id = int(data['api_id'])
    api_hash = data['api_hash']
    session_name = data.get('session_name', 'telethon-shared')
    session_dir = SECRETS / 'session'
    session_dir.mkdir(parents=True, exist_ok=True)
    session_path = session_dir / session_name
    string_session = data.get('session_str')
    return data, api_id, api_hash, session_path, string_session


def json_dumps(obj):
    return (json.dumps(obj, ensure_ascii=False) + '\n').encode('utf-8')


async def iter_dialogs(client, limit=200):
    items = []
    async for dialog in client.iter_dialogs(limit=limit):
        entity = dialog.entity
        items.append({
            'id': getattr(entity, 'id', None),
            'name': dialog.name,
            'title': getattr(entity, 'title', None),
            'username': getattr(entity, 'username', None),
            'is_user': dialog.is_user,
            'is_group': dialog.is_group,
            'is_channel': dialog.is_channel,
            'unread_count': dialog.unread_count,
        })
    return items


async def export_messages(client, peer, limit=20):
    out = []
    async for msg in client.iter_messages(peer, limit=limit):
        out.append({
            'id': msg.id,
            'date': msg.date.isoformat() if msg.date else None,
            'sender_id': msg.sender_id,
            'text': msg.message,
            'out': msg.out,
        })
    return out


async def resolve_peer(client, query):
    try:
        if isinstance(query, int):
            return await client.get_entity(query)
        q = str(query).strip()
        if q.startswith('https://t.me/'):
            q = q.split('https://t.me/', 1)[1].strip('/')
        if q.startswith('@'):
            q = q[1:]
        return await client.get_entity(q)
    except Exception:
        dialogs = await iter_dialogs(client, limit=500)
        qlow = str(query).strip().lower()
        for d in dialogs:
            vals = [d.get('name'), d.get('title'), d.get('username')]
            if any(v and qlow in str(v).lower() for v in vals):
                ident = d.get('username') or d.get('id')
                return await client.get_entity(ident)
        raise


async def handle_command(client, payload):
    cmd = payload.get('cmd')
    if cmd == 'ping':
        me = await client.get_me()
        return {'ok': True, 'cmd': 'ping', 'user': {'id': me.id, 'username': me.username, 'first_name': me.first_name}}
    if cmd == 'dialogs':
        limit = int(payload.get('limit', 100))
        kind = payload.get('kind')
        items = await iter_dialogs(client, limit=limit)
        if kind == 'groups':
            items = [x for x in items if x['is_group'] or x['is_channel']]
        elif kind == 'users':
            items = [x for x in items if x['is_user']]
        return {'ok': True, 'items': items}
    if cmd == 'messages':
        peer = payload['peer']
        limit = int(payload.get('limit', 20))
        entity = await resolve_peer(client, peer)
        items = await export_messages(client, entity, limit=limit)
        return {'ok': True, 'items': items}
    if cmd == 'send_message':
        peer = payload['peer']
        text = payload['text']
        entity = await resolve_peer(client, peer)
        msg = await client.send_message(entity, text)
        return {'ok': True, 'message_id': msg.id}
    return {'ok': False, 'error': f'unknown command: {cmd}'}


async def client_loop():
    cfg, api_id, api_hash, session_path, string_session = load_config()
    session = str(session_path) if session_path.with_suffix('.session').exists() else (StringSession(string_session) if string_session else str(session_path))
    client = TelegramClient(session, api_id, api_hash, device_model=cfg.get('device', 'OpenClaw Host'), system_version=cfg.get('sdk', 'macOS'), app_version=cfg.get('app_version', '1.0'), lang_code=cfg.get('lang_code', 'en'))
    await client.connect()
    if not await client.is_user_authorized():
        raise RuntimeError('Telethon session is not authorized')
    me = await client.get_me()
    STATUS_PATH.write_text(json.dumps({'ok': True, 'pid': os.getpid(), 'user_id': me.id, 'username': me.username, 'first_name': me.first_name, 'ts': time.time()}, ensure_ascii=False, indent=2), encoding='utf-8')
    PID_PATH.write_text(str(os.getpid()), encoding='utf-8')
    try:
        if SOCK_PATH.exists():
            SOCK_PATH.unlink()
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(SOCK_PATH))
        server.listen(5)
        server.setblocking(False)
        loop = asyncio.get_running_loop()
        stop_event = asyncio.Event()

        def _stop(*_):
            stop_event.set()

        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, _stop)
            except NotImplementedError:
                pass

        async def serve_once():
            conn, _ = await loop.sock_accept(server)
            try:
                data = await loop.sock_recv(conn, 1024 * 1024)
                payload = json.loads(data.decode('utf-8'))
                resp = await handle_command(client, payload)
            except Exception as e:
                resp = {'ok': False, 'error': str(e)}
            await loop.sock_sendall(conn, json_dumps(resp))
            conn.close()

        while not stop_event.is_set():
            task = asyncio.create_task(serve_once())
            done, pending = await asyncio.wait({task, asyncio.create_task(stop_event.wait())}, return_when=asyncio.FIRST_COMPLETED)
            for p in pending:
                p.cancel()
        server.close()
    finally:
        try:
            if SOCK_PATH.exists():
                SOCK_PATH.unlink()
        except Exception:
            pass
        await client.disconnect()


if __name__ == '__main__':
    try:
        asyncio.run(client_loop())
    except Exception as e:
        STATUS_PATH.write_text(json.dumps({'ok': False, 'error': str(e), 'ts': time.time()}, ensure_ascii=False, indent=2), encoding='utf-8')
        raise
