# -*- coding: utf-8 -*-
"""AI-タンク 仕様書 PDF 生成器。

フォントは docs/fonts の単体 TTF（Meiryo PDF / MS Gothic PDF）を使い、
生成前に lint_story（英字専用フォントへの日本語指定を止める）を通す。
作り方は ..\..\docs\PDF_作り方の約束.md に従っている。

  実行:  python "AI-タンク\06_検査と生成スクリプト\make_aitank_spec.py"
  出力:  AI-タンク\AI-タンク_仕様書_v1.0.pdf
"""
from __future__ import annotations

import os
import re
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, NextPageTemplate,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
ROOT = os.path.dirname(PROJ)
FONTS = os.path.join(ROOT, 'docs', 'fonts')
TTF = {'Meiryo': 'Meiryo-Regular.ttf', 'Meiryo-Bold': 'Meiryo-Bold.ttf', 'MSGothic': 'MS-Gothic.ttf'}
OUT = os.path.join(PROJ, 'AI-タンク_仕様書_v1.3.pdf')
VER = 'v1.3'
DATE = '2026-12-29'

NAVY = colors.HexColor('#16324a')
ACCENT = colors.HexColor('#2472a8')
RED = colors.HexColor('#c0392b')
GREEN = colors.HexColor('#2e8b57')
AMBER = colors.HexColor('#e8590c')
INK = colors.HexColor('#1b2733')
DIM = colors.HexColor('#6a7787')
LINE = colors.HexColor('#d8e0ea')
BG = colors.HexColor('#f7f9fb')
ZEBRA = colors.HexColor('#eef4fb')
CODEBG = colors.HexColor('#f5f7fa')
WARNBG = colors.HexColor('#fff6e8')
SAFEBG = colors.HexColor('#eef7f1')

LATIN_ONLY_FONTS = {'Courier', 'Courier-Bold', 'Courier-Oblique', 'Helvetica',
                    'Helvetica-Bold', 'Times-Roman', 'Times-Bold', 'Zapf-Dingbats'}
CJK_RE = r'[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]'


# ---------------------------------------------------------------- フォント
def ensure_fonts():
    missing = [n for n in TTF.values() if not os.path.exists(os.path.join(FONTS, n))]
    if missing:
        sys.path.insert(0, os.path.join(ROOT, 'docs'))
        import make_fonts_from_ttc
        make_fonts_from_ttc.main()


def register_fonts():
    ensure_fonts()
    for name, fn in TTF.items():
        pdfmetrics.registerFont(TTFont(name, os.path.join(FONTS, fn)))
    registerFontFamily('Meiryo', normal='Meiryo', bold='Meiryo-Bold',
                       italic='Meiryo', boldItalic='Meiryo-Bold')
    pdfmetrics.registerFontFamily('Meiryo-Bold', normal='Meiryo', bold='Meiryo-Bold',
                                  italic='Meiryo', boldItalic='Meiryo-Bold')
    pdfmetrics.registerFontFamily('MSGothic', normal='MSGothic', bold='MSGothic',
                                  italic='MSGothic', boldItalic='MSGothic')


def lint_story(story):
    """日本語を英字専用フォントで描こうとしていたら生成を止める。"""
    problems = []

    def walk(flows, where):
        for f in flows:
            if isinstance(f, Table):
                for row in f._cellvalues:
                    walk(row if isinstance(row, (list, tuple)) else [row], where + '/table')
            elif isinstance(f, Paragraph):
                text = re.sub(r'<[^>]+>', '', f.text)
                font = getattr(f.style, 'fontName', '')
                if font in LATIN_ONLY_FONTS and re.search(CJK_RE, text):
                    problems.append(f'{where}: font={font} に日本語 '
                                    f'{re.findall(CJK_RE, text)[:6]}')
                bt = getattr(f, 'bulletText', None)
                if bt:
                    bfont = getattr(f.style, 'bulletFontName', 'Times-Roman')
                    if bfont in LATIN_ONLY_FONTS and re.search(CJK_RE, bt):
                        problems.append(f'{where}: bulletFontName={bfont} に日本語 '
                                        f'{re.findall(CJK_RE, bt)[:6]}')
            elif hasattr(f, '_content'):
                walk(f._content, where + f'/{type(f).__name__}')
            for v in list(getattr(f, '__dict__', {}).values()):
                bfont = getattr(v, 'bulletFontName', None)
                if bfont in LATIN_ONLY_FONTS:
                    btxt = getattr(v, 'bulletText', None) or getattr(v, 'start', None)
                    if isinstance(btxt, str) and re.search(CJK_RE, btxt):
                        problems.append(f'{where}/{type(f).__name__}: bulletFontName={bfont}')

    walk(story, 'story')
    if problems:
        raise SystemExit('FONT LINT: 日本語を英字専用フォントで描画しています\n  '
                         + '\n  '.join(problems))


# ---------------------------------------------------------------- スタイル
def styles():
    s = {}
    s['title'] = ParagraphStyle('title', fontName='Meiryo-Bold', fontSize=27, leading=33,
                                textColor=colors.white, alignment=TA_LEFT)
    s['subtitle'] = ParagraphStyle('subtitle', fontName='Meiryo', fontSize=11.5, leading=17,
                                   textColor=colors.HexColor('#cfe0f2'))
    s['sec'] = ParagraphStyle('sec', fontName='Meiryo-Bold', fontSize=13.5, leading=19,
                              textColor=colors.white)
    s['h3'] = ParagraphStyle('h3', fontName='Meiryo-Bold', fontSize=10.8, leading=16,
                             textColor=NAVY, spaceBefore=7, spaceAfter=3)
    s['body'] = ParagraphStyle('body', fontName='Meiryo', fontSize=9.4, leading=15.2,
                               textColor=INK, spaceAfter=4)
    s['bullet'] = ParagraphStyle('bullet', parent=s['body'], leftIndent=12, bulletIndent=2,
                                 spaceAfter=2.2, bulletFontName='MSGothic', bulletFontSize=9.4)
    s['cell'] = ParagraphStyle('cell', fontName='Meiryo', fontSize=8.9, leading=13,
                               textColor=INK)
    s['cellb'] = ParagraphStyle('cellb', parent=s['cell'], fontName='Meiryo-Bold')
    s['cellhead'] = ParagraphStyle('cellhead', parent=s['cell'], fontName='Meiryo-Bold',
                                   textColor=colors.white)
    s['num'] = ParagraphStyle('num', fontName='MSGothic', fontSize=8.6, leading=12.6,
                              textColor=INK, alignment=TA_LEFT)
    s['code'] = ParagraphStyle('code', fontName='MSGothic', fontSize=8.6, leading=13.2,
                               textColor=colors.HexColor('#20272f'))
    s['cap'] = ParagraphStyle('cap', fontName='Meiryo', fontSize=8.2, leading=12.6,
                              textColor=DIM)
    s['note'] = ParagraphStyle('note', fontName='Meiryo', fontSize=9.1, leading=14.6,
                               textColor=INK)
    s['statnum'] = ParagraphStyle('statnum', fontName='Meiryo-Bold', fontSize=15, leading=18,
                                  textColor=NAVY, alignment=TA_LEFT)
    s['statlab'] = ParagraphStyle('statlab', fontName='Meiryo', fontSize=8.4, leading=12,
                                  textColor=DIM, alignment=TA_LEFT)
    return s


# ---------------------------------------------------------------- 部品
class Cover(rl_canvas.Canvas):
    """表紙の帯（ページ装飾は onPage で描くので、ここは文字だけ置く Flowable）。"""


class Band:
    """見出しの帯。番号と題を白ぬきで出す。"""

    def __new__(cls, no, title, s, w, color=NAVY):
        t = Table([[Paragraph(f'{no}', s['sec']), Paragraph(title, s['sec'])]],
                  colWidths=[12 * mm, w - 12 * mm])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), color),
            ('BACKGROUND', (1, 0), (1, 0), color),
            ('LINEBEFORE', (0, 0), (0, 0), 3, ACCENT),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 7),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (0, 0), 5),
        ]))
        t._ai_band = True
        return t


def keep_headers(story):
    """見出しの帯の直後に最低 1 つの要素が来るように固める（帯がページ末尾に残るのを防ぐ）。"""
    out, i = [], 0
    while i < len(story):
        f = story[i]
        if getattr(f, '_ai_band', False) and i + 2 < len(story):
            grp = [f, story[i + 1]]
            nxt = story[i + 2]
            if isinstance(nxt, list):
                out.append(KeepTogether(grp + nxt[:1]))
                out += nxt[1:]
                i += 3
                continue
            out.append(KeepTogether(grp + [nxt]))
            i += 3
            continue
        out.append(f)
        i += 1
    return out


def data_table(rows, s, w, widths, head=True, zebra=True, align=None):
    """表の作り込みを共通化（見出し＝濃色、市松、細罫）。"""
    body = [[Paragraph(c, s['cellhead']) if (head and i == 0) else Paragraph(c, s['cell'])
             for c in row] for i, row in enumerate(rows)]
    t = Table(body, colWidths=widths, repeatRows=1 if head else 0)
    style = [('GRID', (0, 0), (-1, -1), 0.4, LINE),
             ('VALIGN', (0, 0), (-1, -1), 'TOP'),
             ('LEFTPADDING', (0, 0), (-1, -1), 5),
             ('RIGHTPADDING', (0, 0), (-1, -1), 5),
             ('TOPPADDING', (0, 0), (-1, -1), 3.6),
             ('BOTTOMPADDING', (0, 0), (-1, -1), 3.6)]
    if head:
        style += [('BACKGROUND', (0, 0), (-1, 0), NAVY)]
    if zebra:
        start = 1 if head else 0
        for i in range(start, len(rows)):
            if (i - start) % 2 == 1:
                style.append(('BACKGROUND', (0, i), (-1, i), ZEBRA))
    if align:
        for col, a in align.items():
            style.append(('ALIGN', (col, 0), (col, -1), a))
    t.setStyle(TableStyle(style))
    return t


def callout(text, s, w, tone='info', label='注'):
    bg = {'info': CODEBG, 'warn': WARNBG, 'safe': SAFEBG}[tone]
    bar = {'info': ACCENT, 'warn': AMBER, 'safe': GREEN}[tone]
    inner = Table([[Paragraph(f'<b>{label}</b>&nbsp;&nbsp;{text}', s['note'])]],
                  colWidths=[w - 4 * mm - 10])
    inner.setStyle(TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 6),
                               ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                               ('TOPPADDING', (0, 0), (-1, -1), 5),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                               ('BACKGROUND', (0, 0), (-1, -1), bg)]))
    t = Table([['', inner]], colWidths=[4 * mm, w - 4 * mm])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (0, 0), bar),
                           ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('LEFTPADDING', (0, 0), (-1, -1), 0),
                           ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                           ('TOPPADDING', (0, 0), (-1, -1), 0),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
    return t


def code_block(lines, s, w):
    inner = Table([[Paragraph('<br/>'.join(l.replace('&', '&amp;').replace('<', '&lt;')
                                            .replace('>', '&gt;') for l in lines), s['code'])]],
                  colWidths=[w - 2])
    inner.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), CODEBG),
                               ('LINEBEFORE', (0, 0), (0, -1), 3, ACCENT),
                               ('LEFTPADDING', (0, 0), (-1, -1), 8),
                               ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                               ('TOPPADDING', (0, 0), (-1, -1), 6),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
    return inner


def bullets(items, s):
    return [Paragraph(t, s['bullet'], bulletText='・') for t in items]


def diagram(w, h, paint, s):
    """Canvas 直接描画の図。日本語は Meiryo（単体 TTF）で描く。"""

    class _Diagram:
        def __new__(cls):
            from reportlab.platypus import Flowable

            class D(Flowable):
                def __init__(self):
                    Flowable.__init__(self)
                    self.width, self.height = w, h

                def draw(self):
                    paint(self.canv, w, h, s)
            return D()
    return _Diagram()


def box(c, x, y, w, h, title, lines, ec=NAVY, fc=BG, ts=8.6, ls=7.4):
    c.setFillColor(fc)
    c.setStrokeColor(ec)
    c.setLineWidth(0.9)
    c.roundRect(x, y, w, h, 2.6, fill=1, stroke=1)
    c.setFillColor(ec)
    c.setFont('Meiryo-Bold', ts)
    c.drawString(x + 5, y + h - ts - 2.5, title)
    c.setFillColor(INK)
    c.setFont('Meiryo', ls)
    for i, ln in enumerate(lines):
        c.drawString(x + 5, y + h - ts - 2.5 - (i + 1) * (ls + 2.4), ln)


def arrow(c, x1, y1, x2, y2, color=ACCENT, label=None, lw=1.1):
    c.setStrokeColor(color)
    c.setLineWidth(lw)
    c.line(x1, y1, x2, y2)
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    a1, a2 = ang + math.radians(152), ang - math.radians(152)
    L = 3.4
    p = c.beginPath()
    p.moveTo(x2, y2)
    p.lineTo(x2 + L * math.cos(a1), y2 + L * math.sin(a1))
    p.lineTo(x2 + L * math.cos(a2), y2 + L * math.sin(a2))
    p.close()
    c.setFillColor(color)
    c.setStrokeColor(color)
    c.drawPath(p, fill=1, stroke=0)
    if label:
        c.setFillColor(DIM)
        c.setFont('MSGothic', 6.6)
        if abs(x2 - x1) < 1.5:                  # 縦の線はラベルを右に寄せて線と重ねない
            c.setFont('MSGothic', 6.2)
            c.drawString(x1 + 4.2, (y1 + y2) / 2 - 2.4, label)
        else:
            c.drawCentredString((x1 + x2) / 2, (y1 + y2) / 2 + 2.6, label)


def paint_d435_diag(c, w, h, s):
    """図 4: D435 の取り付け（左・正面模式図）と配線（右・信号のつながり）。"""
    gy = 30.0
    # ---- 左: 正面図
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(12, gy, w * 0.52, gy)
    c.setFillColor(BG)
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.0)
    c.roundRect(34, gy, 120, 24, 2, fill=1, stroke=1)
    c.setFillColor(NAVY)
    c.setFont('MSGothic', 6.8)
    c.drawCentredString(94, gy + 8, '車体前部（2 階）')
    mx = 94.0
    c.setStrokeColor(DIM)
    c.setLineWidth(2.4)
    c.line(mx, gy + 24, mx, gy + 86)
    c.setFillColor(ZEBRA)
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.0)
    c.roundRect(mx - 44, gy + 86, 88, 34, 2, fill=1, stroke=1)
    c.setFillColor(NAVY)
    c.setFont('Meiryo-Bold', 8.0)
    c.drawString(mx - 39, gy + 109, 'D435')
    c.setFillColor(INK)
    c.setFont('MSGothic', 6.2)
    c.drawString(mx - 39, gy + 100, 'HUSKYLENS 2 と隣り合わせ')
    c.drawString(mx - 39, gy + 92, '俯角 20〜25°')
    c.setFillColor(colors.white)
    c.setStrokeColor(ACCENT)
    c.setLineWidth(0.8)
    c.circle(mx - 12, gy + 86, 3.2, fill=1, stroke=1)
    c.circle(mx + 12, gy + 86, 3.2, fill=1, stroke=1)
    bx = w * 0.52 - 42
    c.setStrokeColor(GREEN)
    c.setLineWidth(0.9)
    c.setDash(3, 2)
    c.line(mx, gy + 84, bx, gy + 13)
    c.setDash()
    c.setFillColor(colors.HexColor('#fdece9'))
    c.setStrokeColor(RED)
    c.setLineWidth(1.2)
    c.circle(bx, gy + 11, 10, fill=1, stroke=1)
    c.setFillColor(RED)
    c.setFont('MSGothic', 6.4)
    c.drawCentredString(bx, gy + 25, 'ボール Ø19 cm')
    c.setFillColor(DIM)
    c.setFont('MSGothic', 6.4)
    c.drawString(mx + 56, gy + 44, '深度 0.3〜3 m')
    c.setFillColor(NAVY)
    c.setFont('Meiryo-Bold', 7.8)
    c.drawString(12, gy + 128, '正面（取り付け）')
    # ---- 右: 配線（信号のつながり）
    x0 = w * 0.56
    y1 = gy + 66
    c.setFillColor(NAVY)
    c.setFont('Meiryo-Bold', 7.8)
    c.drawString(x0, gy + 128, '配線（信号のつながり）')
    box(c, x0, y1, 66, 34, 'D435', ['USB 3.0', '電気も USB（5 V）'], ec=ACCENT)
    arrow(c, x0 + 66, y1 + 17, x0 + 92, y1 + 17,
          colors.HexColor('#7b1fa2'), 'USB 3.0')
    box(c, x0 + 92, y1 - 12, 108, 58, 'ラズパイ 4',
        ['深度 → 距離・段差の検出', '命令は Uno へ中継', 'ROS 2: realsense2_camera'])
    arrow(c, x0 + 146, y1 - 12, x0 + 146, y1 - 26,
          colors.HexColor('#7b1fa2'), 'USB')
    box(c, x0 + 92, y1 - 70, 108, 44, 'Uno R4（安全系）',
        ['障害物は据え置き', 'D435 の検出を命令で加味'], ec=GREEN)
    c.setFillColor(DIM)
    c.setFont('MSGothic', 6.3)
    c.drawString(x0, 8, 'HUSKYLENS 2 の配線は変更なし。電流計算と給電付きハブは 11 節の注参照')


# ================================================================ 本文
def build(s, w):
    out = []
    P = lambda t, k='body': Paragraph(t, s[k])  # noqa: E731

    # ---- 表紙
    cover = Table([[Paragraph('AI-タンク 仕様書', s['title'])],
                   [Paragraph('屋外（砂利・広場）で地図を作り、自分で走り、覚えさせた物を探しに行く'
                              '履帯（タンク）シャーシの AI-CAR。ゴールポストにボールを押し込んで得点する',
                              s['subtitle'])]],
                  colWidths=[w])
    cover.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), NAVY),
                               ('LEFTPADDING', (0, 0), (-1, -1), 16),
                               ('RIGHTPADDING', (0, 0), (-1, -1), 16),
                               ('TOPPADDING', (0, 0), (-1, 0), 16),
                               ('BOTTOMPADDING', (0, 0), (-1, 0), 2),
                               ('TOPPADDING', (0, 1), (-1, 1), 0),
                               ('BOTTOMPADDING', (0, 1), (-1, 1), 16)]))
    out.append(cover)
    out.append(Spacer(1, 5))

    stats = [['約 7.8 万円', '17 品（16 品＋リポ）の合計。16 品だけで ¥72,763'],
             ['約 3.0 kg', '車体 1.9 kg ＋ 積載。稼働時間の見込み 1.5〜2 時間'],
             ['4 段階', '① ラジコン → ② 安全 → ③ AI → ④ 地図で自動運転'],
             ['状態: 購入済み', '車体とリポは購入済み（2026-12-07 報告）。D435 も購入済み（11 節）。実測（Phase 0）は未着手']]
    card_rows = [[], []]
    for big, small in stats:
        card_rows[0].append(Paragraph(big, s['statnum']))
        card_rows[1].append(Paragraph(small, s['statlab']))
    cw = (w - 3 * 4 * mm) / 4
    cards = Table(card_rows, colWidths=[cw] * 4)
    cards.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), BG),
                               ('LINEBEFORE', (0, 0), (0, -1), 3, ACCENT),
                               ('LINEBEFORE', (1, 0), (1, -1), 1, LINE),
                               ('LINEBEFORE', (2, 0), (2, -1), 1, LINE),
                               ('LINEBEFORE', (3, 0), (3, -1), 1, LINE),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                               ('LEFTPADDING', (0, 0), (-1, -1), 7),
                               ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                               ('TOPPADDING', (0, 0), (-1, 0), 6),
                               ('TOPPADDING', (0, 1), (-1, 1), 1),
                               ('BOTTOMPADDING', (0, 1), (-1, 1), 7)]))
    out.append(cards)
    out.append(Spacer(1, 4))
    meta = data_table([['版', '作成日', '設計の根拠', 'いま決まっていること'],
                       [f'{VER}', DATE,
                        '購入一覧 v5（2026-11-08）／ボール追跡の提案 v3（2026-11-07）／ゴール入れの追加提案（2026-11-10）／D435 購入（2026-12-07）',
                        '役割分担・電源系・接続・段階計画・ゴール入れの方針。寸法と一部型番は届いてからの実測待ち']],
                      s, w, [14 * mm, 24 * mm, 62 * mm, w - 100 * mm])
    out.append(meta)

    # ---- 現状サマリー（2026-12-07 時点）
    out.append(Spacer(1, 4))
    out.append(data_table(
        [['現状（2026-12-07 時点）', '内容'],
         ['設計', '確定済み。構成・接続・電源・BOM（16 品＋リポ 約 ¥78,162）・安全・段階計画・ゴール入れ（10 節）は '
                  '2026-11-10 に確定。寸法と一部型番のみ着荷後の実測待ち'],
         ['機材', '車体とリポは購入済み（2026-12-07 報告・実測写真フォルダは未作成）。D435 も購入済み → 11 節'],
         ['実測', '未着手。Phase 0 チェックシート（05_実測メモ）はすべて空欄。実測を記入し、本仕様書へ反映する'],
         ['ソフト', '未作成。Arduino スケッチと ROS 2 側の実装は Phase 1 から'],
         ['次の一手', '① Phase 0 実測（チェックシートを埋める）→ ② 実測値を反映して v1.7']],
        s, w, [34 * mm, w - 34 * mm]))

    # ---- 1. ねらいと全体像
    out.append(Spacer(1, 8))
    out.append(Band('1', 'ねらいと全体像', s, w))
    out.append(Spacer(1, 5))
    out.append(P('外で<b>地図を作って自分で走り</b>、<b>HUSKYLENS 2 に覚えさせた物を探しに行く</b>ことをねらいとします。'
                 '頭はラズパイ 4（地図と道決め）、足と安全は Arduino Uno R4 WiFi、足まわりは Hiwonder の履帯シャーシです。'
                 'ラズパイ 4 が止まっても、Uno が 0.5 秒で車を止めます。'))
    out += bullets([
        '<b>頭（ラズパイ 4）</b>：Ubuntu 24.04 ＋ ROS 2 Jazzy。LiDAR で地図（slam_toolbox）、'
        '行き先までの道（Nav2）、場所の合わせ込み（エンコーダ＋IMU＋GPS の robot_localization）、スマホ画面・録画・Tailscale',
        '<b>足と安全（Uno R4 WiFi）</b>：ラズパイの命令でモーターを回す、エンコーダの数を返す、'
        '前方 30cm の物・傾き 25°・0.5 秒の通信断・スマホの「止まる」で止める',
        '<b>目（HUSKYLENS 2）</b>：物を覚えて、見つけたら近づいて止まる。UART（D0・D1）＋レベル変換',
        '<b>足まわり</b>：Hiwonder 4ch モーター基板（I2C 番地 0x34）＋ 12V ギアードモーター 2 個（ホールエンコーダ付）',
    ], s)
    out.append(Spacer(1, 4))
    out.append(diagram(w, 85 * mm, paint_sysdiag, s))
    out.append(P('図 1　全体のつながり。赤線＝電気、青線＝I2C、緑線＝UART、紫線＝USB、点線＝Wi-Fi。', 'cap'))

    # ---- 2. 電源系
    out.append(NextPageTemplate('body'))
    out.append(Spacer(1, 6))
    out.append(Band('2', '電源のつくりかた', s, w))
    out.append(Spacer(1, 5))
    out.append(diagram(w, 47 * mm, paint_powerdiag, s))
    out.append(P('図 2　電源の系統。11.1V の太い線は 1 階（2 段の間）だけで終わらせ、ヒューズは＋の線だけに入れます。', 'cap'))
    out.append(Spacer(1, 3))
    out.append(P('使う電気のめやす（11.1V 換算）', 'h3'))
    out.append(data_table(
        [['使うもの', 'ふつう', '最大', 'どこから'],
         ['モーター 2 個', '0.1 A ×2', 'ストール 1.5 A ×2', 'モーター基板（5〜15V）'],
         ['ラズパイ 4', '約 1.0 A', '15 W（約 1.4 A）', 'DROK ① → USB-C'],
         ['LiDAR（STL-27L）', '5V 0.29 A', '起動 0.54 A', 'ラズパイ 4 の USB'],
         ['HUSKYLENS 2', '約 0.3 A', '3 W', 'DROK ②（カメラ専用）'],
         ['Uno R4 ＋ センサー', '約 0.2 A', '—', 'VIN（6〜24V）'],
         ['合計', '—', '約 5 A', 'ヒューズ 7.5 A で守る']],
        s, w, [40 * mm, 28 * mm, 34 * mm, w - 102 * mm], align={1: 'LEFT'}))
    out.append(Spacer(1, 4))
    out.append(callout('5V を 1 個の DROK にまとめると 5 A を超える心配があるため、'
                       '<b>DROK は 2 個</b>に分けます（① ラズパイ 4 と LiDAR・GPS・Uno の信号、② HUSKYLENS 2 だけ）。'
                       'DROK ① の出力は組み込み前にテスターで <b>4.75〜5.25 V</b> を確かめてから差してください。',
                       s, w, 'warn', '分電'))

    # ---- 3. 接続
    out.append(Spacer(1, 8))
    out.append(Band('3', 'Uno R4 WiFi の接続', s, w))
    out.append(Spacer(1, 5))
    pins = [['ピン', 'つなぐ先', '線の色', 'メモ'],
            ['VIN / GND', 'WAGO ＋／−（11.1V）', '赤／黒', '電源 6〜24V'],
            ['D0 (RX) / D1 (TX)', 'レベル変換（BSS138）⇄ HUSKYLENS 2', '白／緑', 'UART（Serial1）。3.3V 側は LV に'],
            ['D2 / D3', '超音波 左 TRIG / ECHO', 'だいだい／むらさき', 'HC-SR04'],
            ['D4 / D5', '超音波 右 TRIG / ECHO', 'だいだい／むらさき', 'HC-SR04'],
            ['A0', '電池電圧（100kΩ／33kΩ の間）', '緑（細）', '12.6 V → 3.1 V'],
            ['SDA / SCL', 'モーター基板（0x34）＋ IMU GY-BNO055（0x28）', '青／黄', 'I2C（Wire）で共用'],
            ['USB-C', 'ラズパイ 4 の USB-A', 'USB ケーブル', '命令は下り、エンコーダの数は上り'],
            ['5V / 3.3V / GND', '超音波 VCC×2、レベル変換 HV／LV、各 GND', '赤／ピンク／黒（細）', '5V はモーター基板につながらない']]
    out.append(data_table(pins, s, w, [30 * mm, 62 * mm, 26 * mm, w - 118 * mm]))
    out.append(Spacer(1, 4))
    out.append(callout('Uno（5V 信号）と HUSKYLENS 2（3.3V 信号）の間は必ず<b>レベル変換</b>を入れます。'
                       'モーター基板の IIC ポートは <b>5V をつなぎません</b>（SCL/SDA/GND の 3 本）。',
                       s, w, 'warn', 'レベル'))

    # ---- 4. 部品の数字
    out.append(Spacer(1, 8))
    out.append(Band('4', '部品の数字（メーカー資料より）', s, w))
    out.append(Spacer(1, 5))
    parts = [['品物', '押さえる数字'],
             ['モーター JGB3865-520R45-12（2 個）', '12 V（7〜13 V）、減速 45:1、150 回転/分、ふつう 0.1 A、ストール 1.5 A、ホールエンコーダ、PH2.0 6 ピン'],
             ['モーター基板 Hiwonder 4ch', 'SA8870C、電源 5〜15 V、1ch 2 A（最大 2.5 A）、5 V 出力 1 A、逆接続保護あり、I2C 番地 0x34'],
             ['車体 Hiwonder DPC-XGL2', '27 × 19.4 cm、2 層で約 1.9 kg、アルミ 2 mm、ばね 8 本、履帯（円周・幅は届いてから現物測定）'],
             ['LiDAR LDROBOT D800（STL-27L）', 'dToF、0.03〜25 m（黒い物は 10 m）、日光 60,000 lux まで、10 回転/秒、5 V 0.29 A（起動 0.54 A）'],
             ['GPS VK-162（u-blox 7 G7020）', 'USB（NMEA）、横 2.5 m 以内、コールド起動 約 29 秒'],
             ['ラズパイ 4 モデル B 4GB', '5 V 3 A（最大 15 W）。ROS 2 Jazzy は Ubuntu 24.04。地図・道計算は Pi5 の約 1/2〜1/3'],
             ['HUSKYLENS 2（DFRobot）', '3.3〜5 V、1.5〜3 W、70 × 58 × 19 mm、90 g、UART / I2C、200 万画素 60 コマ/秒。今回は使用しない'],
             ['Intel RealSense D435（2026-12-07 購入・1 階へ移動済み）',
              'ステレオ深度・ベースライン 50 mm、深度 FOV 87° × 58°、RGB 1920 × 1080、深度 最大 1280 × 720、'
              '理想範囲 0.3〜3 m、USB 3.0、約 72 g（消費は USB から 5 V 約 0.5 A）'],
             ['IMU GY-BNO055', '3〜5 V、I2C 番地 0x28。SDA・SCL が 3.3 V 引き上げかをテスターで確認'],
             ['リポ HOOVO 3S 5200mAh 80C', '57.7 Wh、133 × 43 × 27 mm、351 g、放電 XT60・バランス XH 4 ピン。車全体 約 3.0 kg の見込み']]
    out.append(data_table(parts, s, w, [50 * mm, w - 50 * mm]))

    # ---- 5. 積載
    out.append(Spacer(1, 8))
    out.append(Band('5', '積載の置き場所（案 A）', s, w))
    out.append(Spacer(1, 5))
    out.append(data_table(
        [['置き場所', '何を置く', '寸法のかぎ'],
         ['1 階（上下 2 段の間・柱 50 mm、床 210 × 105 mm）',
          'リポ 5200mAh、battery_tray（押さえ式）、モーター基板（51 × 37）、DROK ①②、ヒューズ、WAGO ×2、D435（移動済み）、電源スイッチ（XT60 から更新）',
          'battery_tray：ストラップ 3 ＋電池 27 ＝ 30 mm → 上のすき間 約 15 mm。11.1 V の太い線はここで終わる'],
         ['2 階（＝蓋の上・上板の上）',
          'Uno R4（68.6 × 53.4）、IMU、レベル変換（ラズパイ 4 は下の箱へ移動）',
          '幅 56.5 mm のラズパイ 4 は下の箱へ'],
         ['2 階の右うしろ', 'なし（電源スイッチは 1 階へ・XT60 から更新）',
           '配線は内側、振動対策は面ファスナー＋結束'],
         ['ふたの上', 'LiDAR（まん中・柱 20 mm）、GPS（うしろ）', '日の光で点が乱れるので直射を避ける配置'],
         ['下の箱', 'Raspberry Pi 4 ＋ ケース（2 階から移動）', 'HC-SR04 は廃止。ケースの固定は 5-4 節'],
         ['全体の大きさ', '—', '長さ 270 × 幅 193 × 高さ 約 231 mm']],
        s, w, [52 * mm, 60 * mm, w - 112 * mm]))
    out.append(Spacer(1, 4))
    out.append(P('3D データ（<font name="MSGothic">08_3Dデータ\\</font>）: '
                 '<font name="MSGothic">battery_tray_v1.0</font>（受け舟・押さえ式：下面を 1 階プレートに直付け、'
                 'ストラップ 3 本で上から押さえ、側面・上面・下面に放熱開口、M3 ×8 は 1 階プレートの既存 ⌀3.2 穴）、'
                 '<font name="MSGothic">integrated_mount</font>（1 階取付・リポ収納部付き）、<font name="MSGothic">backplate</font>、'
                 '<font name="MSGothic">first_floor_plate</font>（1 階ベースプレート）。'
                 'SolidCraft の .sc と印刷用 .stl/.step を同梱（first_floor_plate は .sc のみ）。'
                 'ねじ穴の位置は Phase 0 の実測で確認してから印刷すること', 'body'))
    out.append(Spacer(1, 3))
    out.append(code_block(
        ['1 階（下から見た順）:  [モーター]  battery_tray（押さえ式）← 右側へ引き出す | モーター基板 | DROK① | DROK② | ヒューズ | WAGO＋／− | D435（移動済み）、電源スイッチ（XT60 から更新）',
         '2 階（＝蓋の上）:   Uno R4 WiFi | IMU | レベル変換',
         '2 階（右うしろ）: なし（電源スイッチは 1 階へ・XT60 から更新）',
         'ふたの上:              LiDAR（中央・柱 20 mm） …… GPS（うしろ）',
         '下の箱:              ラズパイ 4 ＋ ケース（HC-SR04 廃止）'], s, w))
    out.append(Spacer(1, 8))
    out.append(Band('5-2', '各階ごとの機材構成（最終版）', s, w))
    out.append(Spacer(1, 5))
    out.append(P('この節は旧「AI-タンク_各階機材構成」資料の内容をまとめた物です。2026-12-27 時点のユーザー最終確認の状態を反映しています。', 'body'))
    out.append(data_table([
        ['階', '機材', '備考'],
        ['1 階', 'リポ HOOVO 3S 5200mAh、受け舟、モーター基板、DROK ①②、ヒューズ、WAGO ×2', '電源スイッチ（XT60 から更新）と D435（移動済み）もここ'],
        ['2 階（蓋の上を含む）', 'Uno R4 WiFi、IMU GY-BNO055、レベル変換、LiDAR LDROBOT D800（真ん中・柱 20 mm）、GPS VK-162（うしろ）', 'カメラなし（HUSKYLENS 2 は今回不使用）。Raspberry Pi 4 は下の箱へ移動。LiDAR と GPS は蓋の上＝2 階として配置'],
        ['下の箱', 'Raspberry Pi 4 ＋ ケース（2 階から移動）', '超音波 HC-SR04 は廃止。ケースの固定は 5-4 節'],
    ], s, w, [20 * mm, 90 * mm, w - 110 * mm]))

    out.append(Spacer(1, 8))
    out.append(Band('5-3', '言葉の定義', s, w))
    out.append(data_table([
        ['言葉', '意味'],
        ['車体', '購入したシャーシその物（履帯・車体・その 2 段の板）。空間ではない'],
        ['車体の中（下の箱）', '車体の下の構造の中。Raspberry Pi 4 ＋ ケースをここに入れる'],
        ['1 階', '1 階の床（ベースプレート）より上・上板より下の空間。リポ・モーター基板・DROK・ヒューズ・WAGO・D435・電源スイッチ'],
        ['2 階（＝蓋の上）', '上板より上の空間と設置面。LiDAR・GPS・Uno R4・IMU・レベル変換'],
    ], s, w, [40 * mm, w - 40 * mm]))

    out.append(Spacer(1, 8))
    out.append(Band('5-4', 'Raspberry Pi 4 放熱ケース（車体の中・3 点固定）', s, w))
    out.append(Spacer(1, 5))
    out.append(P('Raspberry Pi 4 の放熱ケースは車体の中（下の箱）で、1 階ベースプレートの下面に固定する。'
                 'ケース自体が放熱対応（アルミ）なので、追加の放熱設計は行わない。', 'body'))
    out.append(data_table([
        ['項目', '内容'],
        ['ケース外形', '90 × 65 × 厚み 33 mm（放熱対応ケース。放熱はケース本体が担当）'],
        ['固定点', 'ベースプレート下面の 3 点（座標は plate の xmin／ymin からの mm・すべて既存穴で新設なし）: '
                   'P1（87.24, 189.28）⌀3.2（F071）／ P2（87.24, 140.28）⌀3.2（F060）／ P3（14.23, 140.28）⌀3.2（F058）'],
        ['固定金具', 'M3×8〜10 ねじ＋下面からナイロンロックナット。締め付け 0.5〜0.8 N・m 程度'],
        ['ずれ防止', '3 点三角形固定で回転を止める。初回走行後に再締めし、以後定期点検に含む'],
    ], s, w, [30 * mm, w - 30 * mm]))

    # ---- 6. 安全
    out.append(Spacer(1, 8))
    out.append(Band('6', '安全（フェイルセーフ）と電池のあつかい', s, w))
    out.append(Spacer(1, 5))
    out.append(data_table(
        [['止まる条件', 'だれが', '備考'],
         ['前 30 cm の検知（超音波）', '—', 'HC-SR04 は廃止済み'],
         ['段差・穴・低い物（D435 の深度で予知）', 'ラズパイ 4 → Uno',
          'LiDAR（2 次元）が見ない立体物を補う。詳細は 11 節'],
         ['傾き 25°（走ってよいのは 15° まで）', 'Uno R4', 'IMU で監視'],
         ['ラズパイ 4 から 0.5 秒 連絡がない', 'Uno R4', 'ラズパイが止まっても止まる'],
         ['スマホの「止まる」ボタン', 'Uno R4（Wi-Fi 経由）', '物理スイッチも別にあり'],
         ['電池が低い（A0 で電圧監視）', 'Uno R4 → ラズパイ', '10.8 V 減速／10.2 V 停止を既定にする'],
         ['物理キル（電源スイッチ・1 階）', '人が操作', '止めるときはここを切る（XT60 から更新済み）']],
        s, w, [70 * mm, 40 * mm, w - 110 * mm]))
    out.append(Spacer(1, 4))
    out.append(P('電池を出す手順（充電のとき）', 'h3'))
    out.append(code_block(
        ['① 電源スイッチを OFF にする',
         '② XT60 を抜く（黄色い本体を両手で 1 つずつ持ってまっすぐ。線を持たない。ペンチ禁止）',
         '③ バランスの口（XH 4 ピン）にアラームが付いていれば外す（黒い線がはしの向き）',
         '④ 面ファスナーをはがして、電池を横へ約 10 cm 引き出す',
         '⑤ 充電は燃えにくい袋の中で、XT60 とバランスの口の両方をさす（3S・1.0 C＝5.2 A まで、目の届く所で）',
         '戻すときは逆順 ④→③→②→①。XT60 は最後まで押しこみ、すき間がないこと'], s, w))
    out.append(Spacer(1, 3))
    out.append(callout('つなぐ順番は <b>スイッチを切る → − の線 → ＋ の線</b> → テスターで WAGO ＋ が 11〜12.6 V を確認 '
                       '→ Uno を USB でつなぐ前にスイッチを入れる。逆接続・過電流から先に守ります。',
                       s, w, 'safe', '安全'))

    # ---- 7. 進め方と買い物
    out.append(Spacer(1, 8))
    out.append(Band('7', '進め方と買い物の順番', s, w))
    out.append(Spacer(1, 5))
    out.append(data_table(
        [['段階', 'できるようになること', '買う物（品番 No）'],
         ['① ラジコン', 'スマホのブラウザで動かす。エンコーダでまっすぐ走る。LED 行列に顔と電池', '8〜14'],
         ['② 安全', '障害物をよける・傾きすぎたら止まる・Wi-Fi が切れたら止まる', '6（超音波は既にある）'],
         ['③ AI', '物を覚えて自分で探す・見つけたら近づいて止まる。D435 で距離を直接読む（11 節）',
          '5、7（D435 は購入済み）'],
         ['④ 地図で自動運転', 'ラズパイ 4 ＋ LiDAR で地図を作り、スマホで行き先を決めて障害物をよけて進む。GPS で公園内の場所。段差・穴は D435 の深度で予知', '1〜4、11（2 個目）、12（2 組目）'],
         ['⑤ ゴール入れ', 'ゴール検出（Phase 3.5）→ 整列・捕捉・押し出し・得点表示（Phase 5）。10 節に書き方', '追加 約 ¥3,500〜4,900']],
        s, w, [34 * mm, 96 * mm, w - 130 * mm]))
    out.append(Spacer(1, 4))
    out.append(P('16 品の一覧（2026-11-08 時点の税込み、送料別）', 'h3'))
    bom = [['No', '分け前', '品物', '円'],
           ['1', '地図', 'LiDAR LDROBOT D800（STL-27L）キット', '19,980'],
           ['2', '地図', 'GPS VK-162（u-blox 7 G7020、USB）', '1,499'],
           ['3', '頭', 'ラズパイ 4 モデル B 4GB（RS・OKdo 版）', '21,920'],
           ['4', '頭', 'GeeekPi アルミケース（ファンなし）', '1,999'],
           ['5', '目', 'HUSKYLENS 2（AI カメラ）', '15,155'],
           ['6', '目', 'GY-BNO055 9 軸 IMU', '2,400'],
           ['7', '線', 'レベル変換 4ch（BSS138・10 個入り）', '799'],
           ['8', '電', '電源スイッチ 15 A（1 階・XT60 から更新）', '999'],
           ['9', '電', 'エーモン 防水ヒューズホルダー 2889', '598'],
           ['10', '電', 'エーモン 平型ヒューズ 7.5 A（5 個入り）', '233'],
           ['11', '電', 'DROK 降圧 5.2 V 5A（2 個）', '1,976'],
           ['12', '線', 'USB-A → USB-C 30cm L 字（2 本組）', '1,500'],
           ['13', '線', 'ワゴジャパン WFR-5BP（5 個入り）', '764'],
           ['14', '線', 'XT60 オス-メス 線つき 14AWG（2 組）', '999'],
           ['15', '電池', '面ファスナーのベルト 2.5 cm × 5 m', '899'],
           ['16', '電池', 'ゴムシート 20 mm × 2 mm × 3 m（のり付き）', '1,043'],
           ['', '', '<b>16 品の合計</b>', '<b>72,763</b>'],
           ['＋', '電池', 'リポ HOOVO 3S 5200mAh 80C XT60', '5,399'],
           ['', '', '<b>リポ込みの合計（約 7.8 万円）</b>', '<b>78,162</b>']]
    out.append(data_table(bom, s, w, [12 * mm, 18 * mm, w - 48 * mm, 18 * mm],
                          align={3: 'RIGHT'}))
    out.append(Spacer(1, 4))
    out.append(P('すでに持っている物: Uno R4 WiFi、ハイテック X2 AC プラス 200（充電器）、燃えにくい袋、'
                 'リポアラーム、HC-SR04 ×2、100kΩ／33kΩ、ジャンパー線、microSD 512GB、3D プリンター。'
                 'ラズパイ 3（1GB）は地図には力不足なので使いません。'
                 '購入済み: 車体（Hiwonder）とリポ（2026-12-07 報告）。', 'body'))

    # ---- 8. 届いてから
    out.append(Spacer(1, 8))
    out.append(Band('8', '届いてから確かめること', s, w))
    out.append(Spacer(1, 5))
    out.append(P('数値の多くは商品ページと 3D モデルの<b>見込み</b>です。モーター基板・ヒューズ・スイッチの寸法は推定なので、'
                 '届いてから測ってこの仕様書に反映します。記入欄は '
                 '<font name="MSGothic">05_実測メモ\\Phase0_チェックシート.md</font> にあります。', 'body'))
    out.append(Spacer(1, 2))
    out += bullets([
        'モーター基板の「Power supply port」の形（ネジ端子かコネクタか）→ 線の付け方を決める',
        'リポの XT60 がオスかメスか → スイッチの向きを合わせる',
        'HUSKYLENS 2 が 5 V 信号のままで大丈夫か → 大丈夫ならレベル変換は不要',
        'モーター基板の I2C の番地（Hiwonder の見本プログラムで確認、見込みは 0x34）',
        '電池の置き場所：柱 50 mm で 1 階に入るか。受け舟＋ゴム＋バンドで上のすき間 15 mm が残るか。受け舟のねじ穴（M3 ×3）位置',
        'LiDAR キットに USB 変換基板が入っているか／GPS のチップ名（G7020 か）を実機で確認',
        'GY-BNO055 の SDA・SCL が 3.3 V 引き上げか（テスター）→ 5 V 側とレベル変換を入れる',
        'DROK ① の出力が 4.75〜5.25 V か（テスター）',
        'エンコーダの 1 回転あたりの数 → 1 m 走らせて数える',
        'ラズパイ 4 の熱（夏は 80 ℃ 接近で遅くなる）→ 温度を見て風の通る所へ',
        '草・坂：LiDAR が地面や草を「物」と見ることがある → 最初は平らな道・広場で試す',
        '純正履帯の円周と幅 → ゴム履帯（92 cm 級・41 mm 級）の適合を確認',
        'ゴールを入れる場所の地面の凹凸（砂利）→ 目印を置いて押し距離の上限を決める。ゴール幅は 100 cm から始める',
    ], s)

    # ---- 9. ボール追跡（付録）
    out.append(Spacer(1, 8))
    out.append(Band('9', '付録：ボール追跡（砂利でサッカーボールを押す）', s, w, color=GREEN))
    out.append(Spacer(1, 5))
    out.append(P('同じ車体で先に遊ぶ走らせ方として、2026-11-07 に <b>ESP32-CAM ＋ Uno R4 WiFi</b> の簡易構成'
                 '（BOM 約 ¥47,600・予算 5 万円）を提案しています。屋外に PC は持ち込まず、'
                 '検出は車載、調整はスマートフォンのブラウザで行います。', 'body'))
    out.append(code_block(
        ['検出: HSV 二値化（赤: H<10 or H>170, S>90, V>90）→ 最大連結成分 → 面積 A・重心 (cx, cy)',
         '距離: d = k / sqrt(A)   （0.5 / 1 / 2 / 3 m に目印を置いて k を校正）',
         '狙い = ボール現在位置 + 20〜30 cm 先回り（砂利ではボールが減速・不規則に転がる）',
         '|yaw_err| > 25° なら v = 0（その場で旋回）   以内なら v = Kp_dist*(d - d_target)、 vmax = 0.25 m/s',
         'd < 0.25 m: 押出モード（低速一定）。INA226 の電流上昇で「ボールを押した」を検知',
         '未検出 5 秒: 旋回探索（30°/s）→ さらに 5 秒で停止して合図',
         'フェイルセーフ: UART 200 ms 断で停止、I2C 3 連続失敗で停止、10.8 V 減速／10.2 V 停止'], s, w))
    out.append(Spacer(1, 3))
    out += bullets([
        'ボールは<b>赤か黄色のサッカーボール サイズ 3</b>（周長 56〜60 cm・径 約 19 cm・470〜520 g）。黒白は砂利上で検出困難',
        '砂利特化の誤検出対策：面積下限・フレーム間 2 倍変化の無視・3 秒移動量制限',
        '着地点は Lv2＝砂利上でボールを 3〜5 m 押し出して運ぶ',
    ], s)
    out.append(Spacer(1, 3))
    out.append(callout('砂利運用の弱点は履帯グリップ・サスの硬さ・I2C タイムアウト（配線 15 cm 以内、5 V 給電必須）です。'
                       'LiPo とピンを繋ぐケーブル、R4／Pi の取付ネジは<b>同梱されません</b>。', s, w, 'warn', '弱点'))

    # ---- 10. ゴール入れ
    out.append(Spacer(1, 8))
    out.append(Band('10', 'ゴール入れ（ボールを押し込んで得点する）', s, w, color=GREEN))
    out.append(Spacer(1, 5))
    out.append(P('ねらいは「ける」のではなく<b>捕捉して直進で押す</b>ことです。カメラが出す 2 つの方位角を揃えるだけで'
                 '「タンク→ボール→ゴール」が一直線になり、そのまま IMU 直進ロックで押し込みます。'
                 '追加するのはゴール（¥2,500〜3,500）だけで、追加センサーは要りません。', 'body'))
    out.append(Spacer(1, 3))
    out.append(diagram(w, 74 * mm, paint_goal_diag, s))
    out.append(P('図 3　整列の規則。カメラ（タンク前部のマスト）から見て、ボールの方位角 θb とゴール中心の方位角 θg が'
                 '揃うまでその場で旋回し、揃ったら直進だけで押す。破線は整列前（θb − θg ≠ 0）。'
                 '扇形の ±11° はゴール幅 100 cm・距離 2 m のときの余裕（左右 ±40 cm）。'
                 '図は模式的で、タンクとゴールの距離は縮尺が違います。', 'cap'))
    out.append(Spacer(1, 4))
    out.append(P('寸法の余裕（ボールはサイズ 3＝径 約 19 cm）', 'h3'))
    out.append(data_table(
        [['ゴール幅', 'ゴール内をボールが通る余裕', 'タンクが許す角度（2 m 地点）', '評価'],
         ['100 cm（推奨）', '左右 ±40.5 cm', '±11°', 'エンコーダ＋IMU の直進精度 ±3° なら、ねらいは楽'],
         ['120 cm（練習用）', '左右 ±50.5 cm', '±14°', 'いちばん楽。屋外の初めの練習はここから'],
         ['60 cm（小型）', '左右 ±20.5 cm', '±5.9°', '狙えるが砂利ではばらつく。成功したら上げる'],
         ['押し距離', '—', '—', '<b>1.5 m 以内</b>が現実的（人が歩くより遅い速度・砂利で不規則に転がる）']],
        s, w, [30 * mm, 44 * mm, 40 * mm, w - 114 * mm]))
    out.append(Spacer(1, 4))
    out.append(P('整列と押し出し（擬似コード）', 'h3'))
    out.append(code_block(
        ['# 各フレーム: カメラがゴールの 2 本ポスト（オレンジテープ）とボールの枠を出す',
         'theta_g, range_g = goal_pose(post_left_bbox, post_right_bbox)   # 見かけの太さ比から向きと距離',
         'theta_b, d_b     = ball_pose(ball_bbox)                        # d = k / sqrt(A) で校正済みの距離',
         '',
         '# 1) その場で旋回して 2 つの方位角を揃える（ボールを中央に置く）',
         'while |theta_b - theta_g| > 2.0 deg:',
         '    omega = Kp_align * (theta_g - theta_b)      # クリップ ±40 deg/s、デッドバンド 2°',
         '    v = 0                                       # 旋回中は前進しない（履帯がボールを横へ押す）',
         '',
         '# 2) 捕捉: ボールへ低速で近づく。INA226 の電流上昇で接触を確かめる',
         'while not contact_seen(INA226, threshold) and d_b > 0.20 m:  v = v_capture(0.12 m/s)',
         '',
         '# 3) 押し出し: 方位角は凍結。IMU の yaw で直進ロック（±3°）、加速度 0.4 m/s^2 制限',
         'while d_ball < goal_range - 0.25 m:  v = v_push(0.20 m/s); omega = Kp_yaw * yaw_err',
         '',
         '# 4) 得点判定: ボールの枠がゴール領域に入り、面積が小さくなったら GOAL（5 フレーム継続）',
         'if ball_bbox_inside(goal_region) and area_shrinking(n=5):  report_goal(phone)',
         '# 外れた: ボールを追いかけて 1) からやり直す（最大 3 回、だめなら停止して合図）'], s, w))
    out.append(Spacer(1, 3))
    out += bullets([
        '<b>整列は方位角の一致だけ</b>：地図も測距も不要。θb と θg が揃えば、タンク・ボール・ゴールが同一直線上に載ります',
        '<b>旋回中は前進しない</b>：履帯の滑りがボールを横へ押すため、整列→直進の順を厳守します',
        '<b>停止位置</b>：ゴールの手前 25 cm で押し終わり。タンクはゴールに入りません（ボールだけ送出します）',
        '<b>得点の確認はカメラだけ</b>：ゴール枠内に入り、面積が小さくなる（＝離れていく）ことを 5 フレーム見てスマホに GOAL 表示',
    ], s)
    out.append(P('追加で買うもの（ゴール入れだけ）', 'h3'))
    out.append(data_table(
        [['品物', 'ねらい', '概算'],
         ['ゴール（組立式・ネット付き 幅 100 × 高さ 60 cm）', '検出しやすい幅 100 cm にする。塩ビ管自作でも可', '¥2,500〜3,500'],
         ['オレンジ・白のテープ（ポストに巻く／地面の目印）', '砂利とのコントラスト。0.5/1/2/3 m とゴールラインの目印', '¥600'],
         ['<b>追加合計</b>', '既存の BOM（約 ¥78,162／簡易構成 約 ¥47,600）に足す', '<b>約 ¥3,100〜4,100</b>']],
        s, w, [72 * mm, 76 * mm, w - 148 * mm]))
    out.append(Spacer(1, 4))
    out.append(callout('砂利はボールを横に逸らすため、<b>押し直しが前提</b>の成功率になります。合板・短芝・平らなアスファルトなら'
                       '段違いに安定します。真夏の直射日光（約 10 万 lux）では検出が乱れるので、HSV は屋外実光でスマホ調整を'
                       '行ってから決めてください（09 節の HSV 手順と同じ）。', s, w, 'warn', '限界'))
    out.append(Spacer(1, 3))
    out.append(P('段階として <b>Phase 3.5（1〜2日）＝ゴール検出</b>（ポストをオレンジテープにし、スマホの重畳映像で '
                 'θg が出ることを確認）、<b>Phase 5（3〜5日）＝得点</b>（上の擬似コードを Arduino 側とラズパイ側に分けて実装）を'
                 '足します。', 'body'))

    # ---- 11. D435 の活用
    out.append(Spacer(1, 8))
    out.append(Band('11', 'D435 の活用（2026-12-07 購入）', s, w))
    out.append(Spacer(1, 5))
    out.append(P('Intel RealSense D435（ステレオ深度カメラ）を <b>1 階</b>に据え付けます（2026-12-27 に 2 階から移動）。'
                 'HUSKYLENS 2 は今回は使用せず、D435 が<b>距離と地形</b>を持ちます。'
                 '追加費用は 0 円（購入済み・ブラケットは 3D プリント）です。', 'body'))
    out.append(diagram(w, 66 * mm, paint_d435_diag, s))
    out.append(P('図 4　左＝取り付け（正面模式図）、右＝つながり。D435 はラズパイ 4 の USB 3.0 ポートに差すだけで'
                 '電気もデータも USB から賄えます（消費 5 V 約 0.5 A 級）。', 'cap'))
    out.append(Spacer(1, 3))
    out.append(P('役割分担', 'h3'))
    out.append(data_table(
        [['使い道', 'D435 で得られること', '反映する段階'],
         ['ボール・ゴールの距離',
          '深度画像から距離を直接読む（理想範囲 0.3〜3 m）。10 節の面積↔距離の校正（d = k/√A）は検算用に格下げ',
          '③ AI／Phase 3'],
         ['段差・穴・低い物・転石',
          'LiDAR（地面の 1 平面）が見ない立体物を深度で補う。6 節の安全表に追加済み（ラズパイ 4 → Uno）',
          '④ 自動運転／Phase 4'],
         ['ゴールまでの距離制御',
          'θb = θg の整列に距離を足して押し込み距離を制御。10 節の Phase 5（得点）の精度を上げる',
          '⑤ ゴール入れ／Phase 5'],
         ['探索役（変更不要）',
          'HUSKYLENS 2 が覚えた物探しを続け役。UART・レベル変換・DROK ② の配線はそのまま',
          '据え置き']],
        s, w, [36 * mm, 102 * mm, w - 138 * mm]))
    out.append(Spacer(1, 4))
    out.append(P('ソフトの入り口（ROS 2 Jazzy）', 'h3'))
    out.append(code_block(
        ['# ラズパイ 4（Ubuntu 24.04 / ROS 2 Jazzy）',
         'sudo apt install ros-jazzy-realsense2-camera',
         'ros2 launch realsense2_camera rs_launch.py',
         '',
         '# ボールの距離: カラー画像の bbox 中央ピクセルの深度値を mm でそのまま読む',
         'd_ball = aligned_depth_at(ball_bbox_center)   # 校正 d = k/√A は検算用にだけ残す',
         '',
         '# 地形: 点群の下側で地面を当て、前 1 m の段差・穴（しきい 30 mm）を検出 → 回避命令を Uno へ',
         '# 屋外: 太陽光で能動 IR が弱い → 日中はパッシブ Stereo 深度として使用（Phase 3 で実測）'], s, w))
    out.append(Spacer(1, 3))
    out.append(callout('USB 3.0 はラズパイ 4 の<b>青いポート</b>に直挿し（電気もデータも USB から、消費 5 V 約 0.5 A 級）。'
                       'ケーブルは 1 m 以内、面ファスナー＋結束で振動から守ります。Pi 4 の USB 合計は 1.2 A が上限で、'
                       'LiDAR 0.29＋GPS 約 0.1＋D435 約 0.5 ≈ 0.9 A でおさまります。'
                       '再起動やノイズで不安定になったら、<b>5 V 給電付きの USB 3.0 ハブ</b>（約 ¥2,000）を'
                       'DROK ② から供給するのが次善の策です。', s, w, 'warn', 'USB'))
    out.append(Spacer(1, 3))
    out.append(callout('直射日光下では深度が乱れがちです（能動 IR が弱まるため）。ボールの探索・検出は HUSKYLENS 2'
                       '（HSV・09 節）をメインに残し、D435 は距離と段差の読み取りに回します。'
                       '深度の実測は Phase 3 で砂利上で行います。', s, w, 'info', '屋外'))

    # ---- 12. 出典・履歴

    out.append(Spacer(1, 8))
    out.append(Band('12', '出典と改訂', s, w, color=DIM))
    out.append(Spacer(1, 5))
    out.append(data_table(
        [['とった資料', '場所', '生かした節'],
         ['購入一覧 v5（2026-11-08）', '<font name="MSGothic">01_購入一覧\\outdoor_ai_car_v5.pdf</font>',
          '役割分担、16 品＋リポの金額、部品の数字、積載案 A、電源・信号の配線、買う順番、未確認事項'],
         ['ボール追跡 提案 v3（2026-11-07）', '<font name="MSGothic">02_提案書\\PROPOSAL_final.md</font>',
          'HSV 検出、制御則、BOM 約 ¥47,600、砂利の弱点、Phase 0〜4'],
         ['Phase 0 チェックシート（2026-11-10）', '<font name="MSGothic">05_実測メモ\\Phase0_チェックシート.md</font>',
          '届いてから測る欄の記入先'],
         ['ゴール入れの追加提案（2026-11-10）', '本仕様の 10 節（起案: Strata エージェント。余裕の角度の計算は本紙）',
          '整列の規則、ゴール幅の余裕、追加 BOM、Phase 3.5／5'],
         ['D435（2026-12-07 購入）', 'ユーザー購入の報告＋Intel 公表仕様（D400 シリーズ）',
          '11 節の役割分担・深度範囲・取り付け・消費電力']],
        s, w, [46 * mm, 62 * mm, w - 108 * mm]))
    out.append(Spacer(1, 4))
    out.append(data_table(
        [['版', '日付', '内容'],
          ['v1.3', DATE, '08_3Dデータに battery_tray_v1.0（受け舟・押さえ式）を追加：下面を 1 階プレートに直付け、ストラップ 3 本で上から押さえ、側面・上面・下面に放熱開口、M3 ×8 は 1 階プレートの既存 ⌀3.2 穴（x=±36.5）。5 節の 3D データ一覧と積載記述を実態に合わせて訂正（旧 battery_tray.stl／d435_mount.stl の記載を撤去）'],
         ['v1.2', DATE, '5-4 節の訂正：固定点 P2 は既存穴 F060（87.24, 140.28）。v1.1 で追加した F078 は同位置の重複のため撤去し、プレートに新設穴なし（3 点とも既存）。プレート図面 PDF を再生成。あわせて SolidCraft モデル first_floor_plate_v1.0.sc（08_3Dデータ）を追加'],
         ['v1.1', DATE, '5-4 節「Raspberry Pi 4 放熱ケース」追加：車体の中（1 階ベースプレート下面）3 点固定（M3・ナイロンロックナット）。ケース自体が放熱対応のため追加の放熱設計はしない。ベースプレートに ⌀3.2 穴 1 個新設（F078）し、プレート図面 PDF を再生成'],
         ['v1.0', '2026-12-27', '現行最新版として 1.0 に統一。旧 v1.1〜v2.2 の開発履歴は CHANGELOG.md と git に残す'],
        ],
         s, w, [16 * mm, 22 * mm, w - 38 * mm]))
    out.append(Spacer(1, 6))
    out.append(P('この PDF は「文字が欠けて四角に置換される不具合」を出さないための検査を通しています：生成前にフォント検査、'
                 '生成後に本文抽出と描画確認。作り方は <font name="MSGothic">docs\\PDF_作り方の約束.md</font> に書いてあります。', 'cap'))
    return out


# ---------------------------------------------------------------- 図の描画
def boxh(lines, ts, ls, pad=5.5):
    """行内容から箱の高さを計算（余白のでない箱を作るため）。"""
    return ts + 3.0 + len(lines) * (ls + 2.6) + pad


def tier(c, y_top, boxes, xs_ws, ec_list, gap=9):
    """同じ上端に、高さを揃えて箱を並べる（揃えないと線の端が箱の中央に来ずずれる）。"""
    specs = []
    for (title, lines), (x, bw), ec in zip(boxes, xs_ws, ec_list):
        ts, ls = (8.4, 7.2) if len(lines) <= 3 else (8.0, 6.9)
        specs.append((title, lines, x, bw, ec, boxh(lines, ts, ls), ts, ls))
    h = max(sp[5] for sp in specs)
    for title, lines, x, bw, ec, _hgt, ts, ls in specs:
        box(c, x, y_top - h, bw, h, title, lines, ec=ec, ts=ts, ls=ls)
    return h


def cols(n, w, gap):
    bw = (w - gap * (n - 1)) / n
    return [(i * (bw + gap), bw) for i in range(n)]


def paint_sysdiag(c, w, h, s):
    """図 1: 全体のつながり（枠に合わせて詰め、矢印は箱や文字を横切らない）。"""
    g = 10
    top = h - 1
    # 上段: センサー
    xs = cols(5, w, g)
    h1 = tier(c, top, [
        ('LiDAR STL-27L', ['0.03〜25 m（黒 10 m）', '日光 60k lux まで', 'USB → ラズパイ 4']),
        ('GPS VK-162', ['USB（NMEA）', '横 2.5 m 以内', 'コールド起動 29 秒']),
        ('HUSKYLENS 2', ['AI カメラ・200 万画素', 'UART（D0・D1）', '＋レベル変換 3.3 V']),
        ('超音波 ×2', ['HC-SR04 前左右', 'D2〜D5', '前 30 cm']),
        ('IMU GY-BNO055', ['I2C 番地 0x28', '傾き 25° で停止', '3〜5 V']),
    ], xs, [GREEN, GREEN, ACCENT, ACCENT, ACCENT])
    # 中段: 頭と足
    y2 = top - h1 - 33
    pw = w * 0.50
    uw = w - pw - 30
    xs2 = [(0, pw), (pw + 30, uw)]
    h2 = tier(c, y2, [
        ('ラズパイ 4（頭）', ['Ubuntu 24.04 ＋ ROS 2 Jazzy', '地図 slam_toolbox・道 Nav2',
                          '場所＝エンコーダ＋IMU＋GPS', 'スマホ画面・録画・Tailscale']),
        ('Arduino Uno R4 WiFi（足と安全）', ['命令でモーターを回す／数を返す',
                                        '止まる: 前 30 cm・傾き 25°',
                                        '0.5 秒 連絡なし・スマホ「止まる」']),
    ], xs2, [NAVY, RED])
    # 下段: 左は頭の下（スマホ・電源系）、右は足の下（基板・モーター）
    y3 = y2 - h2 - 35
    lw = pw - g
    x3a = [(0, lw / 2), (lw / 2 + g / 2, lw / 2)]
    x3b = [(pw + 30, (uw - g) / 2), (pw + 30 + (uw - g) / 2 + g / 2, (uw - g) / 2)]
    xs3 = x3a + x3b
    h3 = tier(c, y3, [
        ('スマホ（Wi-Fi）', ['地図・映像・行き先', '「止まる」ボタン']),
        ('電源系', ['11.1 V → ヒューズ 7.5 A', 'DROK ① 頭／② カメラ']),
        ('モーター基板 Hiwonder', ['I2C 番地 0x34', '1ch 2 A（最大 2.5 A）']),
        ('モーター 2 個', ['JGB3865 12 V 45:1', 'ホールエンコーダ']),
    ], xs3, [ACCENT, RED, ACCENT, ACCENT])
    # 上段 → 中段（的を絞って扇状に）
    def cx_of(i):
        return xs[i][0] + xs[i][1] / 2.0
    targets = [(0, 0.22, GREEN), (0, 0.62, GREEN), (1, 0.20, ACCENT), (1, 0.58, ACCENT), (1, 0.90, ACCENT)]
    for i, (box_i, fx, col) in enumerate(targets):
        tx = xs2[box_i][0] + xs2[box_i][1] * fx
        arrow(c, cx_of(i), top - h1 - 1, tx, y2 + 1, col)
    # 頭 ⇄ 足（すき間に収まる短いラベルにし、意味は凡例に書く）
    ax0, ax1 = xs2[0][0] + pw, xs2[1][0] - 1
    ay = y2 - h2 / 2.0
    arrow(c, ax0, ay, ax1, ay, ACCENT)
    c.setFillColor(NAVY)
    c.setFont('MSGothic', 6.4)
    c.drawCentredString((ax0 + ax1) / 2.0, ay + 3.6, 'USB')
    # 足 → 基板 → モーター（箱の上面・下面に線を合わせる）
    arrow(c, xs3[2][0] + xs3[2][1] / 2.0, y2 - h2 - 1, xs3[2][0] + xs3[2][1] / 2.0, y3 + 1,
          RED, 'I2C 0x34')
    arrow(c, xs3[2][0] + xs3[2][1], y3 - h3 / 2.0, xs3[3][0], y3 - h3 / 2.0, ACCENT)
    # 頭 ⇄ スマホ（まっすぐ）／電源系 → 頭
    arrow(c, xs3[0][0] + xs3[0][1] / 2.0, y3 + 1, xs3[0][0] + xs3[0][1] / 2.0, y2 - h2 - 1,
          ACCENT, 'Wi-Fi')
    arrow(c, xs3[1][0] + xs3[1][1] / 2.0, y3 + 1, xs3[1][0] + xs3[1][1] / 2.0, y2 - h2 - 1,
          RED, '5 V／11.1 V')
    c.setFillColor(DIM)
    c.setFont('MSGothic', 6.8)
    c.drawString(0, y3 - h3 - 15,
                 '緑＝センサー入力   青＝I2C ／ USB   赤＝電気系・安全系   ラズパイ 4 が止まっても Uno が 0.5 秒で止める')
    c.drawString(0, y3 - h3 - 25,
                 '頭と足の間の線は USB（命令が下り、エンコーダの数が上る）。モーター基板は I2C 番地 0x34、IMU は 0x28 で同じ線にぶら下がる')


def paint_powerdiag(c, w, h, s):
    """図 2: 電源の系統（WAGO からバス線でおろす）。"""
    g = 10
    top = h - 1
    xs = cols(4, w, g)
    h1 = tier(c, top, [
        ('リポ 3S 5200 mAh', ['XT60・バランス XH', '見込み 1.5〜2 時間'],),
        ('電源スイッチ', ['15 A オン／オフ・1 階（XT60 から更新）', '止めるときはここ'],),
        ('ヒューズ 7.5 A', ['エーモン 2889', '＋の線だけ'],),
        ('WAGO ＋／−', ['221-415 ×2（5 本用）', '− は 5 本ともまとめる'],),
    ], xs, [GREEN, RED, RED, NAVY])
    y2 = top - h1 - 36
    h2 = tier(c, y2, [
        ('モーター基板', ['Power port 5〜15 V', '1ch 2 A まで'],),
        ('DROK ①', ['5.2 V を 5.0 V に', 'USB-C → ラズパイ 4'],),
        ('DROK ②', ['5.2 V 5 A', 'HUSKYLENS 2 だけ'],),
        ('Uno R4：VIN／GND', ['6〜24 V', 'A0 で電池電圧 3.1 V'],),
    ], xs, [ACCENT, ACCENT, ACCENT, ACCENT])
    for i in range(3):
        arrow(c, xs[i][0] + xs[i][1], top - h1 / 2.0, xs[i + 1][0] - 1, top - h1 / 2.0, RED)
    # WAGO の下から一本でおろし、横バスで分ける（矢印が箱や文字を横切らない）
    wx = xs[3][0] + xs[3][1] / 2.0
    bus_y = y2 + 22
    c.setStrokeColor(RED)
    c.setLineWidth(1.4)
    c.line(wx, top - h1, wx, bus_y)
    x0 = xs[0][0] + xs[0][1] / 2.0
    x1 = xs[3][0] + xs[3][1] / 2.0
    c.line(x0, bus_y, x1, bus_y)
    for i in range(4):
        cx = xs[i][0] + xs[i][1] / 2.0
        arrow(c, cx, bus_y, cx, y2 + 1, RED)
    c.setFillColor(DIM)
    c.setFont('MSGothic', 6.8)
    c.drawString(0, y2 - h2 - 14,
                 '赤＝＋11.1 V、黒（−）は 5 本とも WAGO − へ。5 V は 2 個の DROK に分ける（1 個だと 5 A 超の心配）')


def paint_goal_diag(c, w, h, s):
    """図 3: 整列の規則（上から見た図）。ラベル同士が重ならない配置。"""
    gx = 252.0                      # ゴール中心（図の中央）
    gy, by, ty, cam_y = 184, 108, 58, 74
    c.setFillColor(NAVY)
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.0)
    c.circle(gx - 54, gy, 5, fill=1, stroke=0)
    c.circle(gx + 54, gy, 5, fill=1, stroke=0)
    c.setDash([2, 2], 0)
    c.line(gx - 54, gy, gx + 54, gy)
    c.setDash([])
    c.setFont('Meiryo-Bold', 7.6)
    c.setFillColor(NAVY)
    c.drawCentredString(gx, gy + 11, 'ゴール幅 100 cm（推奨）　ポストはオレンジテープ')
    c.setStrokeColor(GREEN)
    c.setLineWidth(0.8)
    c.setDash([3, 2], 0)
    c.line(gx, by, gx - 54, gy)
    c.line(gx, by, gx + 54, gy)
    c.setDash([])
    c.setFillColor(GREEN)
    c.setFont('MSGothic', 6.6)
    c.drawCentredString(gx - 104, gy - 16, '±11°（2 m 地点で左右 ±40 cm）')
    c.setFillColor(colors.HexColor('#fdece9'))
    c.setStrokeColor(RED)
    c.setLineWidth(1.1)
    c.circle(gx, by, 13, fill=1, stroke=1)
    c.setFillColor(RED)
    c.setFont('Meiryo-Bold', 7.4)
    c.drawString(gx + 17, by - 3, 'ボール（径 19 cm）')
    c.setFillColor(colors.HexColor('#eef4fb'))
    c.setStrokeColor(NAVY)
    c.rect(gx - 26, ty - 16, 52, 30, fill=1, stroke=1)
    c.setFillColor(NAVY)
    c.setFont('Meiryo-Bold', 7.2)
    c.drawCentredString(gx, ty - 32, 'タンク（履帯）')
    p = c.beginPath()
    p.moveTo(gx, cam_y + 5)
    p.lineTo(gx - 4, cam_y - 2)
    p.lineTo(gx + 4, cam_y - 2)
    p.close()
    c.setFillColor(ACCENT)
    c.setStrokeColor(ACCENT)
    c.drawPath(p, fill=1, stroke=0)
    c.setFont('MSGothic', 6.4)
    c.drawString(gx + 7, cam_y - 1, 'カメラ')
    arrow(c, gx, cam_y + 8, gx, gy - 9, ACCENT, lw=1.3)
    c.setFillColor(ACCENT)
    c.setFont('MSGothic', 6.6)
    c.drawRightString(gx - 9, (cam_y + gy) / 2, '整列後: θb = θg')          # 線の左側に出す
    c.drawRightString(gx - 9, (cam_y + gy) / 2 - 9, '→ 直進だけ')
    ox, oy = 348.0, 64.0
    c.setStrokeColor(DIM)
    c.setLineWidth(0.8)
    c.setDash([2.5, 2], 0)
    c.rect(ox - 22, oy - 14, 44, 24, fill=0, stroke=1)
    c.line(ox, oy + 10, gx + 4, by)
    c.line(ox, oy + 10, gx + 4, gy)
    c.setDash([])
    c.setFillColor(DIM)
    c.setFont('MSGothic', 6.4)
    c.drawCentredString(ox, oy - 24, '整列前')
    c.drawString((ox + gx) / 2 + 4, (oy + by) / 2 - 10, 'θb')
    c.drawString((ox + gx) / 2 + 6, (oy + gy) / 2 + 2, 'θg')
    c.setFont('MSGothic', 6.8)
    c.drawString(10, 12, '実線＝整列後（θb = θg）   破線＝整列前（θb − θg ≠ 0 → その場で旋回）   '
                         '緑の扇＝ゴールに入れる角度の余裕')
    c.drawString(10, 3, '図は模式的（タンクとゴールの距離は縮尺が違います）。整列に地図も測距も不要')


# ---------------------------------------------------------------- 頁装飾
def on_cover(c, doc):
    w, h = A4
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, h - 12 * mm, w, 12 * mm, fill=1, stroke=0)
    c.setFillColor(ACCENT)
    c.rect(0, h - 12.6 * mm, w, 0.6 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont('Meiryo-Bold', 9.6)
    c.drawString(16 * mm, h - 8.2 * mm, 'AI-タンク')
    c.setFont('Meiryo', 8.2)
    c.drawRightString(w - 16 * mm, h - 8.2 * mm, f'屋外 AI-CAR（履帯シャーシ） 仕様書 {VER}')
    c.restoreState()


def on_body(c, doc):
    w, h = A4
    c.saveState()
    c.setStrokeColor(LINE)
    c.setLineWidth(0.5)
    c.line(16 * mm, h - 14 * mm, w - 16 * mm, h - 14 * mm)
    c.setFillColor(DIM)
    c.setFont('Meiryo', 7.6)
    c.drawString(16 * mm, h - 11 * mm, 'AI-タンク 仕様書')
    c.drawRightString(w - 16 * mm, h - 11 * mm, f'{VER}／{DATE}')
    c.line(16 * mm, 13 * mm, w - 16 * mm, 13 * mm)
    c.drawCentredString(w / 2.0, 9 * mm, f'— {c.getPageNumber()} —')
    c.setFont('Meiryo', 6.8)
    c.drawRightString(w - 16 * mm, 9.2 * mm, '寸法・型番の多くは購入時点の見込み。届いてからの実測で更新します')
    c.restoreState()


def main():
    register_fonts()
    s = styles()
    pw, ph = A4
    lm = rm = 16 * mm
    w = pw - lm - rm
    story = keep_headers(build(s, w))
    lint_story(story)

    doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=lm, rightMargin=rm,
                          topMargin=18 * mm, bottomMargin=18 * mm,
                          title='AI-タンク 仕様書', author='Strata エージェント',
                          subject='屋外 AI-CAR（履帯シャーシ）の仕様')
    cover_frame = Frame(lm, ph - 22 * mm - 6 * mm, w, ph - 22 * mm - 12 * mm, id='cover')
    body_frame = Frame(lm, 18 * mm, w, ph - 18 * mm - 18 * mm, id='body')
    doc.addPageTemplates([
        PageTemplate(id='cover', frames=[Frame(lm, 18 * mm, w, ph - 18 * mm - 20 * mm, id='cf')],
                     onPage=on_cover),
        PageTemplate(id='body', frames=[body_frame], onPage=on_body),
    ])
    doc.build(story)
    print('WROTE', OUT, f'({os.path.getsize(OUT) / 1024:.1f} KB)')


if __name__ == '__main__':
    main()
