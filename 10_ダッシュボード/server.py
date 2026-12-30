#!/usr/bin/env python3
# AI-タンク 簡易ダッシュボード（標準ライブラリのみ・ポート 8080）
import hashlib, json, os, shutil, socket, struct, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import dev_diary

try:
    import io
    import numpy as np
    import pyrealsense2 as rs
    from PIL import Image, ImageDraw
    CAM_OK = True
except Exception:
    CAM_OK = False

_cam_lock = threading.Lock()
_cam_color = None
_cam_fps = 0.0
_cam_n = 0
_cam_t = 0.0
_cam_id = 0
_cam_dbg = ''
_dmin = 0
_dmax = 0


def _cam_loop():
    global _cam_color, _cam_fps, _cam_n, _cam_t, _cam_id, _cam_dbg, _dmin, _dmax
    p = None
    while True:
        try:
            if p is not None:
                try:
                    p.stop()
                except Exception:
                    pass
            p = rs.pipeline()
            cfg = rs.config()
            cfg.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
            cfg.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
            p.start(cfg)
            align = rs.align(rs.stream.color)  # 深度をカラーに合わせる
            last_dbg = ''
            stuck_since = time.time()
            errs = 0
            while True:
                try:
                    fr = align.process(p.wait_for_frames(timeout_ms=1000))
                    errs = 0
                    c = fr.get_color_frame()
                    d = fr.get_depth_frame()
                    if not c or not d:
                        continue
                    rgb = np.asanyarray(c.get_data())[:, :, ::-1]
                    raw = np.asanyarray(d.get_data())
                    valid = raw[raw > 0]
                    if valid.size:
                        _dmin = int(valid.min())
                        _dmax = int(valid.max())
                    img = Image.fromarray(rgb)
                    dr = ImageDraw.Draw(img)
                    if _dmin:
                        flat = np.where(raw > 0, raw, np.uint16(65535))
                        iy, ix = np.unravel_index(int(np.argmin(flat)), raw.shape)
                        dr.rectangle((int(ix) - 8, int(iy) - 8, int(ix) + 8, int(iy) + 8),
                                     outline=(0, 255, 0), width=2)
                    bio = io.BytesIO()
                    img.save(bio, 'JPEG', quality=70)
                    _cam_dbg = hashlib.md5(raw.tobytes()).hexdigest()[:10]
                    if _cam_dbg == last_dbg:
                        if time.time() - stuck_since > 5:
                            break  # 深度が 5 秒間ほぼ不変 → 凍結とみなしパイプラインを作り直す
                    else:
                        last_dbg = _cam_dbg
                        stuck_since = time.time()
                    with _cam_lock:
                        _cam_color = bio.getvalue()
                    _cam_id += 1
                    _cam_n += 1
                    now = time.time()
                    if _cam_t == 0:
                        _cam_t = now
                    elif now - _cam_t >= 1.0:
                        _cam_fps = _cam_n / (now - _cam_t)
                        _cam_n = 0
                        _cam_t = now
                except Exception:
                    errs += 1
                    if errs >= 10:
                        break  # 抜差しなどで死んだパイプライン → 作り直す
                    time.sleep(0.5)
        except Exception:
            time.sleep(2)


if CAM_OK:
    threading.Thread(target=_cam_loop, daemon=True).start()


# --- LiDAR（LDROBOT D800 / STL-27L）---
# /dev/ttyUSB0 を 921600 8N1 で読み、47 バイト・パケットを CRC8 で検査して
# 1 回転分の点（角度・距離）をためる。0 度越えでスキャンを確定して差し替える。
_LIDAR_PORT = '/dev/ttyUSB0'
_lidar_lock = threading.Lock()
_lidar = {'points': [], 'hz': 0.0, 'valid': 0, 'bad': 0, 'ts': 0.0}
_lidar_pts = []   # 回転途中の点（平置き [角度, 距離]）。画面のスイープ描画に使う。


def _crc8(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x4D) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def _lidar_loop():
    global _lidar
    try:
        import serial
    except Exception:
        return
    buf = bytearray()
    prev_first = None
    while True:
        try:
            with serial.Serial(_LIDAR_PORT, 921600, timeout=0.2) as port:
                while True:
                    buf.extend(port.read(2048))
                    while True:
                        i = buf.find(b'\x54\x2c')
                        if i < 0:
                            del buf[max(0, len(buf) - 1):]
                            break
                        del buf[:i]
                        if len(buf) < 47:
                            break
                        pkt = bytes(buf[:47])
                        del buf[:47]
                        if _crc8(pkt[:-1]) != pkt[-1]:
                            with _lidar_lock:
                                _lidar['bad'] += 1
                            continue
                        with _lidar_lock:
                            _lidar['valid'] += 1
                        speed, first = struct.unpack_from('<HH', pkt, 2)
                        last, _stamp = struct.unpack_from('<HH', pkt, 42)
                        span = (last - first) % 36000
                        add = []
                        for k in range(12):
                            dist = struct.unpack_from('<H', pkt, 6 + 3 * k)[0]
                            ang = (first + k * span / 11.0) % 36000
                            add.append(round(ang / 100.0, 2))
                            add.append(round(dist / 1000.0, 3))
                        with _lidar_lock:
                            if prev_first is not None and prev_first > 34000 and first < 2000 and _lidar_pts:
                                # 0 度越え → 1 回転確定（通過パケットの点は次のスキャンへ）
                                _lidar['points'] = list(_lidar_pts)
                                _lidar_pts.clear()
                            _lidar_pts.extend(add)
                            _lidar['hz'] = round(speed / 360.0, 2)
                            _lidar['ts'] = time.time()
                        prev_first = first
        except Exception:
            time.sleep(2)


if os.environ.get('AITANK_LIDAR', '1') != '0':   # AITANK_LIDAR=0 で LiDAR スレッド OFF（負荷比較用）
    threading.Thread(target=_lidar_loop, daemon=True).start()


# --- Arduino UNO R4（USB シリアルのハートビート）---
# /dev/ttyACM0 を 115200 で読み、スケッチが 1 秒ごとに流す "UNO OK up=…" を覚える。
# 同じポートから「M <左> <右>\n」（-100〜100）を送ってモーターを動かす（手動操縦）。
_UNO_PORT = '/dev/ttyACM0'
_uno_lock = threading.Lock()
_uno = {'port_ok': False, 'last_line': '', 'ts': 0.0}

# 手動操縦（ダッシュボードのボタンとジョイスティックが共有する）
_drive_lock = threading.Lock()
_drive = {'l': 0, 'r': 0, 'until': 0.0, 'src': '',
          'sent_l': None, 'sent_r': None, 'sent_ts': 0.0}
_last_s = 0.0   # 最後に UNO へ S 行を送った時刻（マトリクス表示用）


def _drive_target(now):
    with _drive_lock:
        if now < _drive['until']:
            return _drive['l'], _drive['r']
        return 0, 0


def _drive_tick(port, now):
    """UNO スレッドから呼ぶ。目標速度を送る（変わったらすぐ、動いた中は 0.2 秒ごと）。"""
    l, r = _drive_target(now)
    with _drive_lock:
        sent = (_drive['sent_l'], _drive['sent_r'])
        last = _drive['sent_ts']
    if (l, r) != sent or ((l or r) and now - last > 0.2):
        try:
            port.write(('M %d %d\n' % (l, r)).encode('ascii'))
            with _drive_lock:
                _drive['sent_l'], _drive['sent_r'], _drive['sent_ts'] = l, r, now
        except Exception:
            pass


def _status_tick(port, now):
    """UNO スレッドから呼ぶ。1 秒ごとに状態行「S mode=<…> estop=<0|1>」を送る。
    UNO のマトリクス表示（status_matrix スケッチ）がモードと非常停止に使う。
    mode: teleop=手動操縦中 / idle=待機。auto は自動運転モジュール導入時に追加する。"""
    global _last_s
    if now - _last_s < 1.0:
        return
    with _drive_lock:
        active = now < _drive['until'] and (_drive['l'] != 0 or _drive['r'] != 0)
    mode = 'teleop' if active else 'idle'
    try:
        port.write(('S mode=%s estop=0\n' % mode).encode('ascii'))
        _last_s = now
    except Exception:
        pass


def _uno_loop():
    try:
        import serial
    except Exception:
        return
    while True:
        try:
            with serial.Serial(_UNO_PORT, 115200, timeout=0.1) as port:
                with _uno_lock:
                    _uno['port_ok'] = True
                while True:
                    line = port.readline().decode('utf-8', 'replace').strip()
                    if line:
                        with _uno_lock:
                            _uno['last_line'] = line[:200]
                            _uno['ts'] = time.time()
                    _drive_tick(port, time.time())
                    _status_tick(port, time.time())
        except Exception:
            with _uno_lock:
                _uno['port_ok'] = False
            time.sleep(2)


if os.environ.get('AITANK_UNO', '1') != '0':   # AITANK_UNO=0 で UNO スレッド OFF
    threading.Thread(target=_uno_loop, daemon=True).start()



BASE = os.path.dirname(os.path.abspath(__file__))

REPO = os.path.join(os.path.dirname(BASE), 'repo')  # ~/AI-tank/repo（30 秒ごとに pull される）
PORT = 8080
REPO = os.path.expanduser('~/AI-tank/repo')
DB = os.path.join(BASE, 'dev_diary.db')

_last_pull = [0.0]
_pull_lock = threading.Lock()

# PC 側の常駐プログラム（open_agent）が受け取る「開く依頼」のキュー。
_openq = []
_openq_id = [0]
_openq_lock = threading.Lock()

_prev_cpu = None


def cpu_pct():
    """4 コアをまとめた CPU 使用率（%）。/proc/stat の差分から。"""
    global _prev_cpu
    try:
        with open('/proc/stat') as f:
            vals = [int(x) for x in f.readline().split()[1:]]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        total = sum(vals)
        if _prev_cpu is None:
            _prev_cpu = (total, idle)
            return None
        dt = total - _prev_cpu[0]
        di = idle - _prev_cpu[1]
        _prev_cpu = (total, idle)
        if dt <= 0:
            return None
        return round((1 - di / dt) * 100, 1)
    except Exception:
        return None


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


def read_power():
    """INA219 系の電力センサー（hwmon）差込時のみ電圧・電流・電力を返す。無ければ None。"""
    try:
        for hw in sorted(os.listdir('/sys/class/hwmon')):
            d = os.path.join('/sys/class/hwmon', hw)
            try:
                name = open(os.path.join(d, 'name')).read().strip()
            except Exception:
                continue
            if not name.lower().startswith('ina'):
                continue
            vals = {}
            for key, fn in (('v', 'in1_input'), ('a', 'curr1_input'), ('w', 'power1_input')):
                try:
                    vals[key] = float(open(os.path.join(d, fn)).read())
                except Exception:
                    vals[key] = None
            if vals['v'] is not None:
                return {'v': round(vals['v'] / 1000.0, 2),
                        'a': round(vals['a'] / 1000.0, 3) if vals['a'] is not None else None,
                        'w': round(vals['w'] / 1000.0, 2) if vals['w'] is not None else None}
    except Exception:
        pass
    return None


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
    out['cam_dbg'] = _cam_dbg
    out['depth_min_mm'] = _dmin
    out['depth_max_mm'] = _dmax
    out['cpu_pct'] = cpu_pct()
    out['cam_fps'] = round(_cam_fps, 1)
    out['power'] = read_power()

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
        if path.startswith('/open/'):
            kind, _, name = path[len('/open/'):].rpartition('/')
            if kind in ('stl', 'sc') and name:
                with _openq_lock:
                    _openq_id[0] += 1
                    _openq.append({'id': _openq_id[0], 'kind': kind, 'name': name})
                body = ('<!doctype html><meta charset="utf-8"><p style="font-family:sans-serif">'
                        'PC へ送りました。ダッシュボードに戻ってください。</p>').encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()
            return
        if path == '/api/openqueue':
            with _openq_lock:
                body = json.dumps(list(_openq), ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(body)
            return
        if path.startswith('/api/openqueue/ack/'):
            qid = path.rsplit('/', 1)[-1]
            with _openq_lock:
                _openq[:] = [q for q in _openq if str(q['id']) != qid]
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            return
        if path == '/snap/color' and CAM_OK:
            with _cam_lock:
                b = _cam_color
            if not b:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header('Content-Type', 'image/jpeg')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(b)
            return
        if path == '/camera/color' and CAM_OK:
            self.send_response(200)
            self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=frame')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                last = -1
                while True:
                    with _cam_lock:
                        cid = _cam_id
                        b = _cam_color
                    if b and cid != last:
                        last = cid
                        self.wfile.write(b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + b + b'\r\n')
                        self.wfile.flush()
                    else:
                        time.sleep(0.005)
            except Exception:
                pass
            return
        if path == '/stl_viewer.html':
            with open(os.path.join(BASE, 'stl_viewer.html'), 'rb') as f:
                body = f.read()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)
            return
        if path.startswith('/img/'):
            name = os.path.basename(path[len('/img/'):])
            fp = os.path.join(BASE, name)
            if os.path.isfile(fp) and fp.lower().endswith('.png'):
                with open(fp, 'rb') as f:
                    body = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()
            return
        if path.startswith('/files/'):
            maybe_pull()
            name = os.path.basename(path[len('/files/'):])
            fp = os.path.join(REPO, '08_3Dデータ', name)
            if os.path.isfile(fp):
                with open(fp, 'rb') as f:
                    body = f.read()
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Disposition', 'attachment; filename="%s"' % name)
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()
            return
        if path == '/api/lidar/scan':
            with _lidar_lock:
                d = {'points': _lidar['points'], 'hz': _lidar['hz'],
                     'valid': _lidar['valid'], 'bad': _lidar['bad'], 'ts': _lidar['ts'],
                     'partial': list(_lidar_pts)}
            body = json.dumps(d, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)
            return
        if path == '/api/drive':
            qs = parse_qs(urlparse(self.path).query)
            try:
                l = int(max(-100, min(100, float(qs.get('l', ['0'])[0]))))
                r = int(max(-100, min(100, float(qs.get('r', ['0'])[0]))))
                ttl = max(0.0, min(2.0, float(qs.get('ttl', ['0.6'])[0])))
                src = qs.get('src', ['web'])[0][:20]
            except ValueError:
                l = r = 0
                ttl = 0.6
                src = 'web'
            with _drive_lock:
                _drive['l'], _drive['r'] = l, r
                _drive['until'] = time.time() + ttl
                _drive['src'] = src
            body = json.dumps({'ok': True, 'l': l, 'r': r, 'ttl': ttl}).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)
            return
        if path == '/api/drive/stop':
            with _drive_lock:
                _drive['l'] = _drive['r'] = 0
                _drive['until'] = 0.0
                _drive['src'] = ''
            body = json.dumps({'ok': True}).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)
            return
        if path == '/api/drive/status':
            now = time.time()
            with _drive_lock:
                d = dict(_drive)
            active = now < d['until']
            out = {'active': active, 'src': d['src'] if active else '',
                   'target': [d['l'], d['r']] if active else [0, 0],
                   'sent': [d['sent_l'], d['sent_r']]}
            body = json.dumps(out, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)
            return
        if path == '/api/uno/status':
            with _uno_lock:
                d = dict(_uno)
            now = time.time()
            d['alive'] = d['port_ok'] and (now - d['ts']) < 5
            d['age'] = round(now - d['ts'], 1) if d['ts'] else None
            body = json.dumps(d, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', 'no-store')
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
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', PORT), H).serve_forever()