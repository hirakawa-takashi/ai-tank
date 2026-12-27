#!/usr/bin/env python3
# u-blox の測位構成を送って、衛星数と HDOP の変化を測る（読み取り専用で計測、設定は UBX で送る）
import time, os

PORT = '/dev/ttyACM0'

def ubx(cls, cid, payload):
    body = bytes([cls, cid, len(payload) & 0xFF, (len(payload) >> 8) & 0xFF]) + payload
    ck_a = 0; ck_b = 0
    for b in body:
        ck_a = (ck_a + b) & 0xFF
        ck_b = (ck_b + ck_a) & 0xFF
    return b'\xB5\x62' + body + bytes([ck_a, ck_b])

def read_gga(seconds):
    """GGA を n 秒読み、(fix, sats, hdop) の平均と点数を返す"""
    fix_n = sat_n = 0; hdop_sum = 0.0; cnt = 0
    end = time.time() + seconds
    with open(PORT, 'rb', buffering=0) as f:
        buf = b''
        while time.time() < end:
            chunk = os.read(f.fileno(), 4096) if hasattr(f, 'fileno') else f.read(4096)
            if not chunk:
                continue
            buf += chunk
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                s = line.decode('ascii', 'ignore').strip()
                if 'GGA' not in s:
                    continue
                p = s.split(',')
                if len(p) < 9:
                    continue
                try:
                    fix = int(p[6])
                    sats = int(p[7])
                    hdop = float(p[8])
                except ValueError:
                    continue
                fix_n += fix; sat_n += sats; hdop_sum += hdop; cnt += 1
    if cnt == 0:
        return None
    return fix_n / cnt, sat_n / cnt, hdop_sum / cnt, cnt

print('before:', read_gga(12))

# CFG-GNSS: GPS(0) GLONASS(6) Galileo(2) を有効化
def block(gnss_id):
    return bytes([gnss_id, 8, 32, 0, 0]) + bytes([1, 0, 0, 0])  # flags bit0 = enable

payload = bytes([0, 0, 0, 3]) + block(0) + block(6) + block(2)
with open(PORT, 'wb') as f:
    f.write(ubx(0x06, 0x3E, payload))
    f.flush()
    time.sleep(0.5)

print('after:', read_gga(15))