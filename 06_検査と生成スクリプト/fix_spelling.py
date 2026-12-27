# -*- coding: utf-8 -*-
"""「ソーカー」→「サッカー」の表記ゆれを直す（自分が作ったファイルだけ）。

  python "AI-タンク\06_検査と生成スクリプト\fix_spelling.py"          # 表示だけ（確認）
  python "AI-タンク\06_検査と生成スクリプト\fix_spelling.py" --apply   # 書き換える
"""
import os
import sys

from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD, NEW = 'ソッカー', 'サッカー'
EXTS = ('.py', '.md', '.html', '.txt')
SELF = os.path.basename(__file__)


def main(apply):
    hits = {}
    for dirpath, _dirs, files in os.walk(PROJ):
        for fn in files:
            if not fn.endswith(EXTS) or fn == SELF:   # 自分の定数を書き換えない
                continue
            p = os.path.join(dirpath, fn)
            txt = open(p, encoding='utf-8-sig').read()
            n = txt.count(OLD)
            if n:
                rel = os.path.relpath(p, PROJ)
                hits[rel] = n
                if apply:
                    open(p, 'w', encoding='utf-8').write(txt.replace(OLD, NEW))
    for rel, n in sorted(hits.items()):
        print(f'{"書き換え" if apply else "古い表記"} {rel}: {n} 箇所')
    if not hits:
        print('対象ファイルに古い表記はありません')

    pdf = os.path.join(PROJ, 'AI-タンク_仕様書_v1.0.pdf')
    if os.path.exists(pdf):
        t = '\n'.join((p.extract_text() or '') for p in PdfReader(pdf).pages)
        print(f'PDF の中味: {OLD}={t.count(OLD)}  {NEW}={t.count(NEW)}')
    # 元資料（履歴として残す側）の状況
    src = []
    for dirpath, _dirs, files in os.walk(PROJ):
        for fn in files:
            if fn.endswith('.pdf') and '仕様書' not in fn:
                t = '\n'.join((p.extract_text() or '') for p in PdfReader(os.path.join(dirpath, fn)).pages)
                if OLD in t:
                    src.append((os.path.relpath(os.path.join(dirpath, fn), PROJ), t.count(OLD)))
    print('PDF 元資料に残る古い表記:', ', '.join(f'{a}({b})' for a, b in src) if src else 'なし')


if __name__ == '__main__':
    main('--apply' in sys.argv)
