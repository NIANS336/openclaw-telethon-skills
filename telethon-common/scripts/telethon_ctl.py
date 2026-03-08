#!/usr/bin/env python3
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'run'
LOGS = ROOT / 'logs'
SECRETS = ROOT / 'secrets'
SOCK_PATH = RUN / 'telethon.sock'
PID_PATH = RUN / 'telethon.pid'
STATUS_PATH = RUN / 'status.json'
DAEMON = ROOT / 'scripts' / 'telethon_daemon.py'
VENV_PY = ROOT / '.venv' / 'bin' / 'python'
LOG_PATH = LOGS / 'daemon.log'


def is_running():
    if not PID_PATH.exists():
        return False
    try:
        pid = int(PID_PATH.read_text().strip())
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def wait_for_socket(timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        if SOCK_PATH.exists():
            return True
        time.sleep(0.2)
    return False


def start():
    if is_running() and SOCK_PATH.exists():
        return {'ok': True, 'message': 'already running'}
    LOGS.mkdir(parents=True, exist_ok=True)
    RUN.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, 'ab') as log:
        p = subprocess.Popen([str(VENV_PY), str(DAEMON)], stdout=log, stderr=log, cwd=str(ROOT))
    if not wait_for_socket():
        return {'ok': False, 'error': 'daemon failed to start', 'status': read_status()}
    return {'ok': True, 'pid': p.pid, 'message': 'started'}


def stop():
    if not PID_PATH.exists():
        return {'ok': True, 'message': 'not running'}
    try:
        pid = int(PID_PATH.read_text().strip())
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    except Exception as e:
        return {'ok': False, 'error': str(e)}
    for _ in range(50):
        if not is_running():
            break
        time.sleep(0.1)
    for path in [PID_PATH, SOCK_PATH]:
        try:
            if path.exists():
                path.unlink()
        except Exception:
            pass
    return {'ok': True, 'message': 'stopped'}


def read_status():
    if STATUS_PATH.exists():
        try:
            return json.loads(STATUS_PATH.read_text(encoding='utf-8'))
        except Exception:
            return {'ok': False, 'error': 'invalid status file'}
    return {'ok': False, 'error': 'no status file'}


def request(payload):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(str(SOCK_PATH))
    s.sendall(json.dumps(payload, ensure_ascii=False).encode('utf-8'))
    s.shutdown(socket.SHUT_WR)
    data = b''
    while True:
        chunk = s.recv(65536)
        if not chunk:
            break
        data += chunk
    s.close()
    return json.loads(data.decode('utf-8'))


def ensure_running():
    res = start()
    if not res.get('ok'):
        raise SystemExit(json.dumps(res, ensure_ascii=False))


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: telethon_ctl.py <start|stop|status|ping|dialogs|groups|messages|send> ...')
    cmd = sys.argv[1]
    if cmd == 'start':
        print(json.dumps(start(), ensure_ascii=False, indent=2))
        return
    if cmd == 'stop':
        print(json.dumps(stop(), ensure_ascii=False, indent=2))
        return
    if cmd == 'status':
        print(json.dumps({'running': is_running(), 'status': read_status()}, ensure_ascii=False, indent=2))
        return
    ensure_running()
    if cmd == 'ping':
        print(json.dumps(request({'cmd': 'ping'}), ensure_ascii=False, indent=2))
        return
    if cmd == 'dialogs':
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 100
        print(json.dumps(request({'cmd': 'dialogs', 'limit': limit}), ensure_ascii=False, indent=2))
        return
    if cmd == 'groups':
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 100
        print(json.dumps(request({'cmd': 'dialogs', 'kind': 'groups', 'limit': limit}), ensure_ascii=False, indent=2))
        return
    if cmd == 'messages':
        if len(sys.argv) < 3:
            raise SystemExit('usage: telethon_ctl.py messages <peer> [limit]')
        peer = sys.argv[2]
        limit = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        print(json.dumps(request({'cmd': 'messages', 'peer': peer, 'limit': limit}), ensure_ascii=False, indent=2))
        return
    if cmd == 'send':
        if len(sys.argv) < 4:
            raise SystemExit('usage: telethon_ctl.py send <peer> <text>')
        peer = sys.argv[2]
        text = ' '.join(sys.argv[3:])
        print(json.dumps(request({'cmd': 'send_message', 'peer': peer, 'text': text}), ensure_ascii=False, indent=2))
        return
    raise SystemExit(f'unknown command: {cmd}')


if __name__ == '__main__':
    main()
