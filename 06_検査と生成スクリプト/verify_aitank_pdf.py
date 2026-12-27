# -*- coding: utf-8 -*-
"""AI-タンク 仕様書 PDF の検査（本文抽出・豆腐マーカー・フォント種別）と描画。

  python "AI-タンク\06_検査と生成スクリプト\verify_aitank_pdf.py" [描画する枚数]
"""
import os
import sys

from pypdf import PdfReader

sys.stdout.reconfigure(encoding='utf-8')
PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PROJ)
PDF = max([p for p in __import__('glob').glob(os.path.join(PROJ, 'AI-タンク_仕様書_v*.pdf'))],
          key=os.path.getmtime)          # 最新の仕様書を対象にする
sys.path.insert(0, os.path.join(ROOT, 'docs'))

KEYS = ['AI-タンク 仕様書', '約 7.8 万円', '72,763', '78,162', 'slam_toolbox', 'Nav2',
        'SA8870C', '0x34', '0x28', 'JGB3865-520R45-12', 'VK-162', 'STL-27L', 'HUSKYLENS 2',
        'フェイルセーフ', 'XT60', '7.5 A', 'DROK', 'WAGO', 'レベル変換', 'Phase 0',
        'サッカーボール サイズ 3', 'sqrt(A)', 'Kp_dist', '10.2 V', '270 × 193',
        'GeeekPi', 'Tailscale', 'robot_localization', '受け舟', '面ファスナー',
        # 10 節（ゴール入れ）
        'ゴール入れ', 'θb = θg', '±11°', 'GOAL', '図 4 左＝取り付け',
        'Phase 3.5', 'Phase 5', '3,500', 'Kp_align', 'yaw_err', 'ゴール幅 100 cm']
TOFU = ['□', '■', '\ufffd', '_glyph', 'notdef']


def main():
    r = PdfReader(PDF)
    txt = '\n'.join((p.extract_text() or '') for p in r.pages)
    cjk = sum(1 for c in txt if 0x3000 <= ord(c) <= 0x9fff)
    types = set()
    for pg in r.pages:
        try:
            for ref in pg['/Resources']['/Font'].values():
                types.add(str(ref.get_object().get('/Subtype')))
        except Exception:                                # noqa: BLE001
            pass
    bad = [k for k in KEYS if k not in txt]
    tofu = [t for t in TOFU if t in txt]
    print(f'pages={len(r.pages)} bytes={os.path.getsize(PDF) / 1024:.1f}KB '
          f'抽出文字={len(txt)} CJK={cjk}')
    print(f'フォント={",".join(t[1:] for t in sorted(types))}')
    print('見出し・キーワード 欠落:', bad if bad else 'none')
    print('豆腐マーカー:', tofu if tofu else 'none')
    print('箇条書きの・:', 'あり' if '・' in txt else 'なし')
    ok = not bad and not tofu and cjk > 800 and '/Type3' not in types
    print(f'RESULT: {"ALL CHECKS PASS" if ok else "FAIL"}')

    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(r.pages)
    import render_pdf
    render_pdf.render(PDF, os.path.join(PROJ, 'render'), n, scale=2.2)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
