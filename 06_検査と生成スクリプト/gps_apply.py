#!/usr/bin/env python3
# u-blox GPS に multi-GNSS（GPS+GLONASS+Galileo）を有効化する設定を送る。
# 起動時（@reboot）に 1 回実行し、モジュール再起動後も衛星数を守れるようにする。
import time

PORT = '/dev/ttyACM0'

def ubx(cls, cid, payload):
    body = bytes([cls, cid, len(payload) & 0xFF, (len(payload) >> 8) & 0xFF]) + payload
    ck_a = 0; ck_b = 0
    for b in body:
        ck_a = (ck_a + b) & 0xFF
        ck_b = (ck_b + ck_a) & 0xFF
    return b'\xB5\x62' + body + bytes([ck_a, ck_b])

def block(gnss_id):
    return bytes([gnss_id, 8, 32, 0, 0]) + bytes([1, 0, 0, 0])  # flags bit0 = enable

payload = bytes([0, 0, 0, 3]) + block(0) + block(6) + block(2)
for _ in range(10):
    try:
        with open(PORT, 'wb') as f:
            f.write(ubx(0x06, 0x3E, payload))
            f.flush()
        break
    except OSError:
        time.sleep(3)