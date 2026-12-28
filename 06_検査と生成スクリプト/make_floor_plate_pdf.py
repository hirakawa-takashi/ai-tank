# -*- coding: utf-8 -*-
r"""AI-タンク 1階タンク板（ベース版）詳細図面 PDF 生成器。

実行:  python "AI-タンク/06_検査と生成スクリプト/make_floor_plate_pdf.py"
出力:  AI-タンク/09_車体調査/first_floor_plate_drawing.pdf

first_floor_plate_holes.csv の座標（x_from_xmin_edge_mm / y_from_ymin_edge_mm）を
1:1（A4 印刷）で描く。round_hole は円、opening_or_slot は両端丸めの角形。
"""
from __future__ import annotations

import csv
import itertools
import os
import sys

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
CSV = os.path.join(PROJ, '09_車体調査', 'first_floor_plate_holes.csv')
OUT = os.path.join(PROJ, '09_車体調査', 'first_floor_plate_drawing.pdf')
FONTS = os.path.join(os.path.dirname(PROJ), 'docs', 'fonts')
pdfmetrics.registerFont(TTFont('Meiryo', os.path.join(FONTS, 'Meiryo-Regular.ttf')))

PW, PH = 101.47, 210.896          # 板の幅 × 長さ（mm）
S = 72.0 / 25.4                   # 1 mm あたりのポイント数（reportlab は pt 単位）
X0, Y0 = 32.0, 30.0               # 板左下-corner のページ座標（mm）

page_w, page_h = A4
c = canvas.Canvas(OUT, pagesize=A4)

# タイトル
c.setFillColorRGB(0, 0, 0)
c.setFont('Meiryo', 14)
c.drawString(20, page_h - 24, '1階タンク板 詳細図面（ベース版）')
c.setFont('Meiryo', 8.5)
c.drawString(20, page_h - 36, '出典: first_floor_plate_holes.csv・単位 mm・板 101.47 × 210.90・縮尺 1:1（A4 印刷）')

# 板外形
c.setLineWidth(0.6)
c.rect(X0 * S, Y0 * S, PW * S, PH * S)

# 穴とスリット
c.setLineWidth(0.4)
with open(CSV, newline='', encoding='utf-8-sig') as f:
    # 先頭 2 行はメタ情報（unit / reference）。3 行目が実際のヘッダー。
    rows = list(csv.DictReader(itertools.islice(f, 2, None)))
for r in rows:
    cx = float(r['x_from_xmin_edge_mm'])
    cy = float(r['y_from_ymin_edge_mm'])
    X = (X0 + cx) * S
    Y = (Y0 + cy) * S
    if r['type'] == 'round_hole':
        d = float(r['diameter_mm'])
        c.circle(X, Y, d / 2 * S)
    else:
        w = float(r['width_x_mm'])
        h = float(r['height_y_mm'])
        c.roundRect(X - w / 2 * S, Y - h / 2 * S,
                    w * S, h * S, min(w, h) / 2 * S)

# 寸法（赤）
c.setStrokeColorRGB(0.75, 0, 0)
c.setFillColorRGB(0.75, 0, 0)
c.setLineWidth(0.5)
wy = (Y0 + PH + 8) * S
c.line(X0 * S, wy, (X0 + PW) * S, wy)
c.line(X0 * S, wy - 2 * S, X0 * S, wy + 2 * S)
c.line((X0 + PW) * S, wy - 2 * S, (X0 + PW) * S, wy + 2 * S)
c.setFont('Meiryo', 9)
c.drawCentredString((X0 + PW / 2) * S, wy + 3, 'W 101.5')
lx = (X0 - 8) * S
c.line(lx, Y0 * S, lx, (Y0 + PH) * S)
c.line(lx - 2 * S, Y0 * S, lx + 2 * S, Y0 * S)
c.line(lx - 2 * S, (Y0 + PH) * S, lx + 2 * S, (Y0 + PH) * S)
c.saveState()
c.translate(lx - 3, (Y0 + PH / 2) * S)
c.rotate(90)
c.drawCentredString(0, 0, 'L 210.9')
c.restoreState()

# 注記
c.setFillColorRGB(0, 0, 0)
c.setFont('Meiryo', 7.5)
c.drawString(20, 16, 'Feature sizes are the values from the CSV. Slots have rounded ends. Total length L assumes symmetry (ymax = 105.448).')

c.showPage()
c.save()
print('written:', OUT)