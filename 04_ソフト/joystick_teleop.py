#!/usr/bin/env python3
# AI-タンク ワイヤレスハンドル操作中継（標準ライブラリのみ）
#
# 2.4G レシーバー（Xbox モード）の /dev/input/js0 を読み、
# ダッシュボードの /api/drive へ左右速度として流す。
#
#   左スティック Y（軸 1）: 前後（上＝前進）
#   左スティック X（軸 0）: 旋回（右＋）
#   デッドマン: A ボタン（304）を押している間だけ反応する。離すと即停止。
#
# 実行: python3 joystick_teleop.py
# 環境変数: AITANK_JS（既定 /dev/input/js0）、AITANK_API（既定 http://127.0.0.1:8080）

import os
import struct
import time
import urllib.parse
import urllib.request

JS = os.environ.get('AITANK_JS', '/dev/input/js0')
API = os.environ.get('AITANK_API', 'http://127.0.0.1:8080')
DEADMAN = 304          # A ボタン（Linux input コード BTN_SOUTH）
DEAD = 0.08            # スティックの死区
HZ = 20                # 送信間隔

ax = {}
btn = {}


def post(path, params):
    url = API + path
    if params:
        url += '?' + urllib.parse.urlencode(params)
    try:
        urllib.request.urlopen(url, timeout=0.5).read()
        return True
    except Exception:
        return False


def targets():
    x = ax.get(0, 0) / 32767.0
    y = -ax.get(1, 0) / 32767.0       # 上＝前進
    x = x if abs(x) > DEAD else 0.0
    y = y if abs(y) > DEAD else 0.0
    l = max(-1.0, min(1.0, y + x))
    r = max(-1.0, min(1.0, y - x))
    return int(round(l * 100)), int(round(r * 100))


def main():
    last = None
    while True:
        if not os.path.exists(JS):
            time.sleep(2)
            continue
        try:
            fd = os.open(JS, os.O_RDONLY | os.O_NONBLOCK)
        except OSError:
            time.sleep(2)
            continue
        try:
            while True:
                try:
                    data = os.read(fd, 8 * 64)
                    for i in range(0, len(data) - len(data) % 8, 8):
                        _t, v, typ, num = struct.unpack('<iHbB', data[i:i + 8])
                        if typ & 1:
                            ax[num] = v - 65536 if v > 32767 else v
                        elif typ & 2:
                            btn[num] = 0 if v == 0 else 1
                except BlockingIOError:
                    pass
                held = btn.get(DEADMAN, 0)
                if held:
                    l, r = targets()
                    if (l, r) != last or (l or r):
                        post('/api/drive', {'l': l, 'r': r, 'ttl': '0.6', 'src': 'js'})
                        last = (l, r)
                elif last is not None:
                    post('/api/drive/stop', None)
                    last = None
                time.sleep(1.0 / HZ)
        except OSError:
            pass
        finally:
            try:
                os.close(fd)
            except Exception:
                pass
            if last is not None:
                post('/api/drive/stop', None)
            last = None
        time.sleep(1)


if __name__ == '__main__':
    main()