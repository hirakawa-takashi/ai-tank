#!/usr/bin/env python3
# AI-タンク 簡易ダッシュボード（標準ライブラリのみ・ポート 8080）
import json, os, shutil, socket, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import dev_diary

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = 8080
REPO = os.path.expanduser('~/AI-tank/repo')
DB = os.path.join(BASE, 'dev_diary.db')

_last_pull = [0.0]
_pull_lock = threading.Lock()


def maybe_pull():
    """30 秒に 1 回だけ、GitHub から main を取り直す（失敗しても無視）。"""
    now = time.time()
    with _pull_lock:
        if now - _last_pull[0] < 30:
            return
        _last_pull[0] = now
        try:
            subprocess.run(['git', '-C', REPO, 'pull', '--ff-only'],
                           capture_output=True, text=True, timeout=20)
        except Exception:
            pass


def status():
    out = {}
    try:  # CPU 温度
        out['cpu_temp_c'] = round(float(open('/sys/class/thermal/thermal_zone0/temp').read()) / 1000.0, 1)
    except Exception:
        out['cpu_temp_c'] = None
    out['cpu_load'] = [round(x, 2) for x in os.getloadavg()]
    info = {}
    with open('/proc/meminfo') as f:
        for line in f:
            k, v = line.split(':', 1)
            info[k.strip()] = int(v.strip().split()[0])   # kB
    total = info['MemTotal']
    avail = info.get('MemAvailable', info.get('MemFree', 0))
    out['mem_total_mb'] = total // 1024
    out['mem_used_mb'] = (total - avail) // 1024
    du = shutil.disk_usage('/')
    out['disk_total_gb'] = round(du.total / 2**30, 1)
    out['disk_used_gb'] = round(du.used / 2**30, 1)
    out['uptime_s'] = int(float(open('/proc/uptime').read().split()[0]))
    try:
        out['ip'] = subprocess.run(['hostname', '-I'], capture_output=True, text=True, timeout=3).stdout.split()[0]
    except Exception:
        out['ip'] = socket.gethostbyname(socket.gethostname())
    out['hostname'] = socket.gethostname()
    out['time'] = time.strftime('%Y-%m-%d %H:%M:%S')
    return out


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/status':
            body = json.dumps(status()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(body)
            return
        if path == '/api/devlog':
            qs = parse_qs(urlparse(self.path).query)
            maybe_pull()
            body = json.dumps(dev_diary.query_dev_diary(
                REPO, DB,
                days=qs.get('days', ['7'])[0],
                before=qs.get('before', [''])[0],
                tag=qs.get('tag', [''])[0]), ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(body)
            return
        try:
            with open(os.path.join(BASE, 'index.html'), 'rb') as f:
                body = f.read()
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', PORT), H).serve_forever()