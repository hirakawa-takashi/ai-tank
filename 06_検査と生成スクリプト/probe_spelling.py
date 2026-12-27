# -*- coding: utf-8 -*-
"""PDF 抽出文字とスクリプト内の表記を文字レベルで確かめる。"""
import os
import re
import sys

from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(PROJ, '06_検査と生成スクリプト')
pdf = os.path.join(PROJ, 'AI-タンク_仕様書_v1.0.pdf')
t = '\n'.join((p.extract_text() or '') for p in PdfReader(pdf).pages)

print('--- PDF 抽出の中の「ボール」前後（コードポイント）---')
for m in list(re.finditer('ボール', t))[:4]:
    seg = t[max(0, m.start() - 6):m.start() + 8]
    print(repr(seg), [hex(ord(c)) for c in seg])

for name in ('make_aitank_spec.py', 'verify_aitank_pdf.py'):
    src = open(os.path.join(HERE, name), encoding='utf-8-sig').read()
    print(f'--- {name} ---')
    print('  ソーカー:', src.count('ソーカー'), '/ サッカー:', src.count('サッカー'))
    for ln in src.splitlines():
        if 'ボール' in ln:
            print('   行:', ln.strip()[:96])
