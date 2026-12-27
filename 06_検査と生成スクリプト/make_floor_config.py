# -*- coding: utf-8 -*-
"""AI-タンク 各階ごとの機材構成 PDF 生成器。

実行:  python "AI-タンク\\06_検査と生成スクリプト\\make_floor_config.py"
出力:  AI-タンク\\AI-タンク_各階機材構成_v1.0.pdf
"""
from __future__ import annotations

import os
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
ROOT = os.path.dirname(PROJ)
FONTS = os.path.join(ROOT, 'docs', 'fonts')
TTF = {'Meiryo': 'Meiryo-Regular.ttf', 'Meiryo-Bold': 'Meiryo-Bold.ttf', 'MSGothic': 'MS-Gothic.ttf'}

OUT = os.path.join(PROJ, 'AI-タンク_各階機材構成_v1.0.pdf')
VER = 'v1.0'
DATE = '2026-12-27'

NAVY = colors.HexColor('#16324a')
ACCENT = colors.HexColor('#2472a8')
LINE = colors.HexColor('#c9d4de')

pdfmetrics.registerFont(TTFont('Meiryo', os.path.join(FONTS, TTF['Meiryo'])))
pdfmetrics.registerFont(TTFont('Meiryo-Bold', os.path.join(FONTS, TTF['Meiryo-Bold'])))
pdfmetrics.registerFont(TTFont('MSGothic', os.path.join(FONTS, TTF['MSGothic'])))
registerFontFamily('Meiryo', normal='Meiryo', bold='Meiryo-Bold', italic='Meiryo', boldItalic='Meiryo-Bold')

body = ParagraphStyle('body', fontName='Meiryo', fontSize=9, leading=14)
h1 = ParagraphStyle('h1', fontName='Meiryo-Bold', fontSize=16, leading=22, textColor=NAVY)
h3 = ParagraphStyle('h3', fontName='Meiryo-Bold', fontSize=11, leading=16, textColor=ACCENT, spaceBefore=6)
cap = ParagraphStyle('cap', fontName='Meiryo', fontSize=8, leading=12, textColor=colors.HexColor('#555555'))


def table(rows, widths):
    data = [[Paragraph(c, body) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Meiryo'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#eef3f8')),
        ('GRID', (0, 0), (-1, -1), 0.5, LINE),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    return t


def build():
    w = A4[0] - 30 * mm
    out = [Paragraph('AI-タンク 各階ごとの機材構成（最終版）', h1),
           Spacer(1, 2),
           Paragraph(f'{VER}・{DATE}・仕様書 v1.9 と同じ状態（D435 は 1 階、電源スイッチは XT60 から更新のうえ 1 階、HUSKYLENS 2 は今回不使用）', cap),
           Spacer(1, 8)]

    out.append(Paragraph('1 階', h3))
    out.append(table([
        ['機材', '備考'],
        ['リポ HOOVO 3S 5200mAh 80C', '受け舟にはめ、右側へ引き出す'],
        ['モーター基板 Hiwonder 4ch', '51 × 37 mm'],
        ['DROK ①（頭）／DROK ②（カメラ専用）', '11.1 V から 5 V 系統'],
        ['ヒューズ 7.5 A', '＋線'],
        ['WAGO ×2', '電源の分岐'],
        ['Intel RealSense D435', '2 階から移動済み'],
        ['電源スイッチ', 'XT60 から更新・1 階へ移動済み'],
    ], [70 * mm, w - 70 * mm]))

    out.append(Paragraph('2 階（蓋の上を含む）', h3))
    out.append(table([
        ['機材', '備考'],
        ['Raspberry Pi 4', '下の箱へ移動（2 階には Uno R4・IMU・レベル変換のみ）'],
        ['Arduino Uno R4 WiFi', '68.6 × 53.4 mm'],
        ['IMU GY-BNO055', 'ジャイロ＋加速度＋地磁気（9 軸）'],
        ['レベル変換', '3.3 V と 5 V の間の変換'],
        ['（カメラなし）', 'HUSKYLENS 2 は今回不使用・D435・電源スイッチは 1 階'],
        ['LiDAR LDROBOT D800', '蓋の上（2 階と同じ意味）・真ん中・柱 20 mm'],
        ['GPS VK-162', '蓋の上（2 階と同じ意味）・うしろ'],
    ], [70 * mm, w - 70 * mm]))

    out.append(Paragraph('下の箱', h3))
    out.append(table([
        ['機材', '備考'],
        ['Raspberry Pi 4 ＋ ケース', '2 階から移動込み（94 × 63 × 25 mm）'],
        ['（超音波 HC-SR04）', '廃止'],
    ], [70 * mm, w - 70 * mm]))

    out.append(Spacer(1, 10))
    out.append(Paragraph('改訂履歴', h3))
    out.append(table([
        ['版', '日', '内容'],
        ['v1.0', DATE, '現行最新版として 1.0 に統一（旧 v1.1〜v1.2 の履歴は CHANGELOG.md）'],
    ], [20 * mm, 25 * mm, w - 45 * mm]))

    doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                          topMargin=15 * mm, bottomMargin=15 * mm)
    frame = Frame(doc.leftMargin, doc.bottomMargin, w, A4[1] - 30 * mm, id='f')
    doc.addPageTemplates([PageTemplate(id='p', frames=[frame])])
    doc.build(out)
    print('WROTE', OUT, f'({os.path.getsize(OUT) / 1024:.1f} KB)')


if __name__ == '__main__':
    build()