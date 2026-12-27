# -*- coding: utf-8 -*-
"""v5 購入一覧 PDF の本文をテキストファイルに書き出す（仕様書の材料）。"""
import os
import sys

from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')
D = r'C:\Users\hirak\Documents\Strata\Workspace\AI-タンク\01_購入一覧'
out_dir = r'C:\Users\hirak\Documents\Strata\Workspace\AI-タンク\06_検査と生成スクリプト'
for name in ('outdoor_ai_car_v5.pdf', 'outdoor_ai_car_final.pdf'):
    r = PdfReader(os.path.join(D, name))
    txt = '\n'.join(f'--- p{i} ---\n{(p.extract_text() or "")}' for i, p in enumerate(r.pages, 1))
    out = os.path.join(out_dir, os.path.splitext(name)[0] + '.txt')
    open(out, 'w', encoding='utf-8').write(txt)
    print('WROTE', out, len(txt), 'chars')
