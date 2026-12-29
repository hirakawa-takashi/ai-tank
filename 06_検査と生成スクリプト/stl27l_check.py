# -*- coding: utf-8 -*-
"""STL-27L (D800) シリアル検証: 921600 8N1 で CRC 有効フレームを確認する。

使い方: python3 stl27l_check.py /dev/ttyUSB0
出典: LDROBOT D800 / STL-27L 開発ガイド（openelab wiki）の検査スクリプト。
パケット: 47 バイト、ヘッダ 0x54 0x2C、CRC8 多項式 0x4D。
"""
import collections
import struct
import sys
import time

import serial


def crc8(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x4D) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


buffer = bytearray()
counts = collections.Counter()
with serial.Serial(sys.argv[1], 921600, bytesize=8, parity="N", stopbits=1,
                   timeout=0.1, xonxoff=False, rtscts=False, dsrdtr=False) as port:
    finish = time.monotonic() + 8
    while time.monotonic() < finish:
        buffer.extend(port.read(2048))
        while True:
            start = buffer.find(b"\x54\x2c")
            if start < 0:
                buffer[:] = buffer[-1:]
                break
            del buffer[:start]
            if len(buffer) < 47:
                break
            packet = bytes(buffer[:47])
            if crc8(packet[:-1]) != packet[-1]:
                counts["bad_crc"] += 1
                del buffer[0]
                continue
            del buffer[:47]
            counts["valid"] += 1
            speed, first = struct.unpack_from("<HH", packet, 2)
            last, stamp_ms = struct.unpack_from("<HH", packet, 42)
            span = (last - first) % 36000
            ranges = [struct.unpack_from("<H", packet, 6 + 3*i)[0] / 1000
                      for i in range(12)]
            if counts["valid"] == 1 or counts["valid"] % 1000 == 0:
                print("valid", counts["valid"], "rotation Hz", round(speed / 360, 3),
                      "start deg", first / 100, "span deg", span / 100,
                      "first range m", ranges[0], "device ms", stamp_ms)
print(dict(counts))
if not counts["valid"]:
    raise SystemExit("No CRC-valid frames: check port, 921600 baud, power and TX wiring")