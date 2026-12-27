# -*- coding: utf-8 -*-
"""仕様書 PDF の本文で □ が出ている位置と、数値の割れ目を特定する。"""
import os
import sys

from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r = PdfReader(os.path.join(PROJ, 'AI-タンク_仕様書_v1.0.pdf'))
for i, p in enumerate(r.pages, 1):
    t = p.extract_text() or ''
    for j, c in enumerate(t):
        if c == '\u25a1':
            ctx = t[max(0, j - 60):j + 40].replace('\n', '⏎')
            print(f'p{i} □ at {j}: …{ctx}…')
            print('   前後のコードポイント:', [hex(ord(x)) for x in t[max(0, j - 3):j + 3]])
    for probe in ('78,', '162', '72,763'):
        k = t.find(probe)
        if k >= 0:
            print(f'p{i} 「{probe}」: …{t[max(0, k - 40):k + 40]}…'.replace('\n', '⏎'))
