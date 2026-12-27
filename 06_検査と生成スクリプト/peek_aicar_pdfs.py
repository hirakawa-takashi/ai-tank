# -*- coding: utf-8 -*-
"""aicar フォルダの PDF 資料を要約用に読み出す（ページ数・見出し・冒頭）。"""
import os
import re
import sys

from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')
D = r'C:\Users\hirak\Documents\Strata\Workspace\aicar'
for name in sorted(os.listdir(D)):
    if not name.endswith('.pdf'):
        continue
    r = PdfReader(os.path.join(D, name))
    txt = '\n'.join((p.extract_text() or '') for p in r.pages)
    cjk = sum(1 for c in txt if 0x3000 <= ord(c) <= 0x9fff)
    print('==', name, 'pages=', len(r.pages), 'bytes=', os.path.getsize(os.path.join(D, name)),
          'cjk=', cjk)
    heads = [ln.strip() for ln in txt.splitlines()
             if re.match(r'^(?:[0-9]+[\.．]|[0-9]+\s|Phase|Phase\b|BOM|BOM|予算|合計|シャーシ)', ln.strip())]
    for h in heads[:14]:
        print('   ·', h[:110])
    print('   冒頭:', txt.strip().splitlines()[0][:110] if txt.strip() else '(テキストなし)')
