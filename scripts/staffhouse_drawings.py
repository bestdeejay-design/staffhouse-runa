#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор чертежей стафф-хауса «Рунская» (рабочая документация, стадия Р).

Единая модель здания → комплект SVG-чертежей в staffhouse/drawings/.
Правка модели (комнаты, проёмы, окна) перестраивает весь комплект.

Запуск:  python3 scripts/staffhouse_drawings.py
"""

import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "staffhouse", "drawings")

# ─────────────────────────────────────────────────────────────────────────────
# Модель здания: локальная система координат, метры.
# x: 0…16.8 — вдоль длинной оси (0 = юго-восточный торец, 16.8 = северо-западный)
# y: 0…10.8 — поперёк (0 = юго-западный фасад, 10.8 = северо-восточный фасад)
# ─────────────────────────────────────────────────────────────────────────────
W, D = 16.8, 10.8          # габарит здания, м
WALL = 0.2                 # толщина стены, м
H1, H2 = 2.8, 2.6          # высоты этажей в чистоте, м
FLR = 0.25                 # толщина перекрытия, м
ROOF_H = 2.45              # подъём конька над аттиком, м

# Отметки, м (модель — редакция 2, после пожарной правки)
Z_CEIL1 = H1               # +2,80 — низ перекрытия 1-го этажа
Z_FLOOR2 = H1 + FLR        # +3,05 — пол 2-го этажа
Z_CEIL2 = Z_FLOOR2 + H2    # +5,65 — низ перекрытия 2-го этажа
Z_ATTIC = Z_CEIL2 + FLR    # +5,90 — верх перекрытия 2-го этажа (аттик)
Z_RIDGE = Z_ATTIC + ROOF_H # +8,35 — конёк (конёк вдоль длинной оси, y = 5,4)

# Границы участка в той же локальной системе (u, v) и его МСК-69-координаты.
PLOT_CORNERS_UV = [(0.0, 0.0), (24.4, 0.0), (24.4, 19.8), (0.0, 19.8)]
PLOT_CORNERS_XY = [(321647.80, 1239346.76), (321663.72, 1239328.17),
                   (321680.15, 1239339.37), (321664.29, 1239358.95)]
PLOT_AREA = 500.0
# Здание в координатах участка (u = x + 3.0, v = y + 4.0).
# Северный отступ 5,0 м — подъезд пожарных автомобилей с улицы (СП 4.13130, п. 8.1.6).
B_OFF_U, B_OFF_V = 3.0, 4.0

# Помещения: (номер, наименование, x0, y0, x1, y1)
LEVEL1 = [
    ("1.01", "Тамбур входа",            0.2, 0.2,  2.4, 2.6),
    ("1.02", "Холл (входной)",          0.2, 2.6,  2.4, 5.4),
    ("1.03", "Кухня-столовая-гостиная", 2.4, 0.2,  9.2, 5.4),
    ("1.04", "Гостиная встреч",         9.2, 0.2, 13.2, 5.4),
    ("1.05", "Спальня С-0 (дежурные)", 13.2, 0.2, 16.6, 4.0),
    ("1.06", "Холл (ответвление)",     13.2, 4.0, 16.6, 5.4),
    ("1.07", "Холл (основной)",         0.2, 5.4, 16.6, 7.4),
    ("1.08", "Тепловое хозяйство",      0.2, 7.4,  2.6, 10.6),
    ("1.09", "Санузел",                 2.6, 7.4,  4.4, 10.6),
    ("1.10", "Постирочная",             4.4, 7.4,  7.2, 10.6),
    ("1.11", "Склад / хозинвентарь",    7.2, 7.4,  9.2, 10.6),
    ("1.12", "Холл и лестница",         9.2, 7.4, 12.8, 10.6),
    ("1.13", "Кабинет / мастерская",   12.8, 7.4, 15.4, 10.6),
    ("1.14", "Холл (Л-участок)",       15.4, 7.4, 16.6, 10.6),
]
LEVEL2 = [
    ("2.01", "Апартамент А-1: комната",  0.2, 0.2,  3.8, 3.6),
    ("2.02", "Апартамент А-1: санузел",  0.2, 3.6,  2.0, 5.4),
    ("2.03", "Апартамент А-1: прихожая", 2.0, 3.6,  3.8, 5.4),
    ("2.04", "Апартамент А-2: комната",  3.8, 0.2,  7.4, 3.6),
    ("2.05", "Апартамент А-2: санузел",  3.8, 3.6,  5.6, 5.4),
    ("2.06", "Апартамент А-2: прихожая", 5.6, 3.6,  7.4, 5.4),
    ("2.07", "Спальня С-1",              7.4, 0.2, 10.6, 5.4),
    ("2.08", "Спальня С-2",             10.6, 0.2, 13.8, 5.4),
    ("2.09", "Кабинет / комната отдыха",13.8, 0.2, 16.6, 5.4),
    ("2.10", "Холл",                     0.2, 5.4, 16.6, 7.4),
    ("2.11", "Спальня С-3",              0.2, 7.4,  4.0, 10.6),
    ("2.12", "Душевая",                  4.0, 7.4,  5.8, 10.6),
    ("2.13", "Санузел",                  5.8, 7.4,  7.6, 10.6),
    ("2.14", "Умывальная",               7.6, 7.4,  9.2, 10.6),
    ("2.15", "Холл (Л) и лестница", 9.2, 7.4, 16.6, 10.6),
]
# Проём перекрытия над лестницей (2-й этаж): x = 11,55…12,8, y = 9,4…10,6.
STAIR_VOID = (11.55, 9.4, 12.8, 10.6)

# Наружная открытая металлическая лестница со 2-го этажа (СП 1.13130.2020, п. 7.1.2):
# проём-выход в торцевой стене x = 16,6 (северо-западный торец), y = 8,6…9,5;
# марш идёт вдоль торца на юг: верхняя ступень у двери (y = 9,05), горизонтальная
# проекция 3,20 м, нижняя ступень y = 5,85; ширина марша 1,0 м, уклон ≈ 46° (≤ 60°),
# ступени решётчатые ≥ 0,2 м, ограждение 1,2 м.
OUT_STAIR_TOP_Y = 9.05     # y верхней ступени (середина проёма)
OUT_STAIR_RUN = 3.20       # горизонтальная проекция марша, м
OUT_STAIR_BOT_Y = OUT_STAIR_TOP_Y - OUT_STAIR_RUN   # 5,85 — y нижней ступени
OUT_STAIR_W = 1.0          # ширина марша, м

# Проёмы: (уровень, тип, ориентация, координата, ширина, подпись)
#   orient 'h' — проём в стене, идущей вдоль X (стена «горизонтальная»)
#   orient 'v' — проём в стене, идущей вдоль Y
DOORS = [
    # 1-й этаж
    (1, "ext", "h", 0.2, 0.5, 0.9, "Вход"),
    (1, "door", "h", 2.6, 0.9, 0.7, ""),
    (1, "open", "v", 2.4, 3.0, 1.6, ""),
    (1, "door", "h", 5.4, 1.0, 0.9, ""),
    (1, "open", "h", 5.4, 5.0, 2.4, ""),
    (1, "door", "h", 0.2, 4.6, 0.9, ""),
    (1, "door", "h", 5.4, 10.6, 0.8, ""),
    (1, "door", "h", 4.0, 15.0, 0.8, ""),
    (1, "open", "h", 5.4, 14.4, 2.2, ""),
    (1, "door", "h", 7.4, 1.0, 0.8, ""),
    (1, "door", "h", 7.4, 3.0, 0.7, ""),
    (1, "door", "h", 7.4, 5.2, 0.8, ""),
    (1, "door", "h", 7.4, 7.6, 0.8, ""),
    (1, "door", "h", 7.4, 13.0, 0.8, ""),
    (1, "door", "h", 7.4, 15.5, 0.8, ""),
    (1, "door", "v", 15.4, 8.4, 0.8, ""),
    (1, "ext", "h", 10.6, 15.5, 0.9, "Эвак. выход"),
    # 2-й этаж
    (2, "door", "h", 5.4, 2.6, 0.8, ""),
    (2, "door", "h", 3.6, 2.8, 0.8, ""),
    (2, "door", "v", 2.0, 4.0, 0.7, ""),
    (2, "door", "h", 5.4, 6.0, 0.8, ""),
    (2, "door", "h", 3.6, 6.4, 0.8, ""),
    (2, "door", "v", 5.6, 4.0, 0.7, ""),
    (2, "door", "h", 5.4, 8.6, 0.8, ""),
    (2, "door", "h", 5.4, 11.8, 0.8, ""),
    (2, "door", "h", 5.4, 14.8, 0.8, ""),
    (2, "ext", "v", 16.6, 8.6, 0.9, "Эвак. выход"),
    (2, "door", "h", 7.4, 1.6, 0.8, ""),
    (2, "door", "h", 7.4, 4.4, 0.7, ""),
    (2, "door", "h", 7.4, 6.2, 0.7, ""),
    (2, "door", "h", 7.4, 8.0, 0.7, ""),
]
# Окна: (уровень, ориентация, координата, ширина, подпись)
#   orient 'h' — в стене вдоль X (фасад/перегородка «горизонтальная»)
#   orient 'v' — в стене вдоль Y
WINDOWS = [
    (1, "h", 0.2, 1.6, 0.6, ""),
    (1, "h", 0.2, 2.8, 1.5, ""),
    (1, "h", 0.2, 5.8, 1.5, ""),
    (1, "h", 0.2, 10.4, 1.5, ""),
    (1, "h", 0.2, 14.2, 1.2, ""),
    (1, "h", 10.6, 0.8, 0.8, ""),
    (1, "h", 10.6, 3.2, 0.8, ""),
    (1, "h", 10.6, 5.2, 1.2, ""),
    (1, "h", 10.6, 7.4, 0.6, ""),
    (1, "h", 10.6, 14.3, 1.0, ""),
    (2, "h", 0.2, 0.8, 1.5, ""),
    (2, "h", 0.2, 4.4, 1.5, ""),
    (2, "h", 0.2, 8.0, 1.5, ""),
    (2, "h", 0.2, 11.2, 1.5, ""),
    (2, "h", 0.2, 14.4, 1.5, ""),
    (2, "h", 10.6, 0.7, 1.5, ""),
    (2, "h", 10.6, 2.5, 1.5, ""),
    (2, "h", 10.6, 4.8, 0.6, ""),
    (2, "h", 10.6, 6.2, 0.6, ""),
    (2, "h", 10.6, 7.6, 0.6, ""),
    (2, "h", 10.6, 14.0, 1.5, ""),
]
# Лестница 3-го типа (НГ, сталь): (уровень, x0, y0, длина марша, ширина, направление)
# Марш вдоль северной стены лестничного узла 1.12 (9,2…12,8 × 7,4…10,6):
# подъём с запада на восток, 14 ступеней 200/250 мм, ширина 1,2 м в свету.
STAIR = (1, 9.25, 9.4, 3.5, 1.2, "up")


def check_openings():
    """Проёмы (двери) и окна на одном участке стены не должны накладываться."""
    problems = []
    for lvl in (1, 2):
        walls = sorted({d[3] for d in DOORS if d[0] == lvl and d[2] == "h"} |
                       {w[2] for w in WINDOWS if w[0] == lvl})
        for wall in walls:
            segs = []
            for l, kind, o, w, st, wd, _ in DOORS:
                if l == lvl and o == "h" and abs(w - wall) < 0.01:
                    segs.append(("дверь", st, st + wd))
            for l, o, w, st, wd, _ in WINDOWS:
                if l == lvl and abs(w - wall) < 0.01:
                    segs.append(("окно", st, st + wd))
            for i in range(len(segs)):
                for j in range(i + 1, len(segs)):
                    a, b = segs[i], segs[j]
                    if a[1] < b[2] - 1e-6 and b[1] < a[2] - 1e-6:
                        problems.append(
                            "уровень %d, стена %.1f: %s %.2f–%.2f пересекает %s %.2f–%.2f"
                            % (lvl, wall, a[0], a[1], a[2], b[0], b[1], b[2]))
    if problems:
        raise SystemExit("НАЛОЖЕНИЕ ПРОЁМОВ:\n" + "\n".join(problems))
    return True

FILL = {
    "sleep": "#eef3ec", "apt": "#e2efe0", "bath": "#dcebf5", "kitchen": "#fbf3dd",
    "meet": "#fdf0e4", "tech": "#f1ede1", "office": "#f3ecf2", "corr": "#f7f6f0",
    "guest": "#e8f0e4",
}
KIND = {
    "1.05": "sleep", "2.07": "sleep", "2.08": "sleep", "2.11": "sleep",
    "2.01": "apt", "2.04": "apt", "2.02": "bath", "2.05": "bath",
    "1.09": "bath", "2.12": "bath", "2.13": "bath", "2.14": "bath",
    "1.03": "kitchen", "1.04": "meet", "2.09": "office", "1.13": "office",
    "1.08": "tech", "1.10": "tech", "1.11": "tech",
    "1.01": "corr", "1.02": "corr", "1.06": "corr", "1.07": "corr",
    "1.12": "corr", "1.14": "corr", "2.03": "corr", "2.06": "corr",
    "2.10": "corr", "2.15": "corr",
}


def area(r):
    return (r[4] - r[2]) * (r[5] - r[3])


# ── SVG-помощники ────────────────────────────────────────────────────────────
class Sheet:
    def __init__(self, w=594, h=420, scale=10, title="", subtitle="", code=""):
        self.w, self.h, self.s = w, h, scale
        self.parts = []
        self.title, self.subtitle, self.code = title, subtitle, code

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill="none", stroke="#26312b", sw=0.4, dash=None, extra=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}{extra}/>')

    def line(self, x1, y1, x2, y2, stroke="#26312b", sw=0.4, dash=None, cap="butt"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d} stroke-linecap="{cap}"/>')

    def text(self, x, y, t, size=3.0, fill="#26312b", anchor="middle", weight="normal",
             rot=None, style=""):
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot is not None else ""
        st = f' font-style="{style}"' if style else ""

        def esc(s):
            return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

        t = str(t)
        if "\n" in t:                       # многострочная подпись — отдельными tspan
            spans = []
            for i, ln in enumerate(t.split("\n")):
                dy = 0 if i == 0 else size * 1.25
                spans.append(f'<tspan x="{x:.2f}" dy="{dy:.2f}">{esc(ln)}</tspan>')
            self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" '
                     f'text-anchor="{anchor}" font-weight="{weight}"{st}{tr}>{"".join(spans)}</text>')
            return
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}" font-weight="{weight}"{st}{tr}>{esc(t)}</text>')

    def path(self, d, stroke="#26312b", sw=0.4, fill="none", dash=None):
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{ds}/>')

    def circle(self, cx, cy, r, fill="#fff", stroke="#26312b", sw=0.4):
        self.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"/>')

    def dim_h(self, x1, x2, y, label, off=0.0, size=2.6):
        self.line(x1, y + off, x2, y + off, "#8a9a8e", 0.25)
        self.line(x1, y + off - 1.2, x1, y + off + 1.2, "#8a9a8e", 0.25)
        self.line(x2, y + off - 1.2, x2, y + off + 1.2, "#8a9a8e", 0.25)
        self.text((x1 + x2) / 2, y + off - 1.6, label, size, "#5d6b62")

    def dim_v(self, y1, y2, x, label, off=0.0, size=2.6):
        self.line(x + off, y1, x + off, y2, "#8a9a8e", 0.25)
        self.line(x + off - 1.2, y1, x + off + 1.2, y1, "#8a9a8e", 0.25)
        self.line(x + off - 1.2, y2, x + off + 1.2, y2, "#8a9a8e", 0.25)
        self.add(f'<text x="{x + off - 1.6:.2f}" y="{(y1 + y2) / 2:.2f}" font-size="{size}" '
                 f'fill="#5d6b62" text-anchor="middle" '
                 f'transform="rotate(-90 {x + off - 1.6:.2f} {(y1 + y2) / 2:.2f})">{label}</text>')

    def north(self, cx, cy, angle_deg, size=14):
        """Угол — отклонение от вертикали «вверх», против часовой стрелки (°)."""
        a = math.radians(angle_deg)
        dx, dy = math.sin(a), -math.cos(a)
        px, py = -dy, dx
        apex = (cx + dx * size, cy + dy * size)
        b1 = (cx + px * size * 0.30, cy + py * size * 0.30)
        b2 = (cx - px * size * 0.30, cy - py * size * 0.30)
        self.add(f'<path d="M{apex[0]:.2f} {apex[1]:.2f} L{b1[0]:.2f} {b1[1]:.2f} '
                 f'L{b2[0]:.2f} {b2[1]:.2f} Z" fill="#26312b"/>')
        self.text(cx + dx * (size + 2.2), cy + dy * (size + 2.2), "С", size * 0.55,
                  "#26312b", weight="bold")

    def render(self):
        head = (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" '
                f'viewBox="0 0 {self.w} {self.h}" font-family="Helvetica, Arial, sans-serif">\n'
                f'<rect width="{self.w}" height="{self.h}" fill="#ffffff"/>\n')
        # штамп
        head += (f'<rect x="{self.w - 190:.1f}" y="{self.h - 26:.1f}" width="188" height="24" '
                 f'fill="none" stroke="#26312b" stroke-width="0.4"/>\n')
        head += (f'<line x1="{self.w - 190:.1f}" y1="{self.h - 14:.1f}" x2="{self.w - 2:.1f}" '
                 f'y2="{self.h - 14:.1f}" stroke="#26312b" stroke-width="0.4"/>\n')
        head += (f'<line x1="{self.w - 120:.1f}" y1="{self.h - 26:.1f}" x2="{self.w - 120:.1f}" '
                 f'y2="{self.h - 2:.1f}" stroke="#26312b" stroke-width="0.4"/>\n')
        head += (f'<text x="{self.w - 186:.1f}" y="{self.h - 18:.1f}" font-size="3.4" '
                 f'fill="#26312b">{self.title}</text>\n')
        head += (f'<text x="{self.w - 186:.1f}" y="{self.h - 8:.1f}" font-size="3.0" '
                 f'fill="#5d6b62">{self.subtitle}</text>\n')
        head += (f'<text x="{self.w - 116:.1f}" y="{self.h - 18:.1f}" font-size="3.4" '
                 f'fill="#26312b">{self.code}</text>\n')
        head += (f'<text x="{self.w - 116:.1f}" y="{self.h - 8:.1f}" font-size="3.0" '
                 f'fill="#5d6b62">Стафф-хаус «Рунская» · РД · 2026</text>\n')
        return head + "\n".join(self.parts) + "\n</svg>\n"

    def save(self, name):
        path = os.path.join(OUT, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.render())
        return path


# ── Планы этажей ─────────────────────────────────────────────────────────────
def door_symbol(sh, cx, cy, w, orient, kind):
    """Проём: стирает участок стены, рисует полотно и дугу открывания."""
    t = 0.2
    if orient == "h":       # стена идёт вдоль X
        sh.rect(cx - w / 2, cy - t / 2, w, t, fill="#ffffff", stroke="none")
        sh.line(cx - w / 2, cy, cx - w / 2, cy - w * 0.85, "#5d6b62", 0.3)
        sh.path(f"M{cx - w / 2:.2f} {cy - w * 0.85:.2f} A{w * 0.85:.2f} {w * 0.85:.2f} 0 0 1 "
                f"{cx + w / 2 - w * 0.15:.2f} {cy:.2f}", "#8a9a8e", 0.25)
        if kind == "ext":
            sh.add(f'<path d="M{cx - w / 2:.2f} {cy - 0.6:.2f} L{cx + w / 2:.2f} {cy - 0.6:.2f} '
                   f'L{cx + w / 2:.2f} {cy + 0.6:.2f} L{cx - w / 2:.2f} {cy + 0.6:.2f} Z" '
                   f'fill="#ffffff" stroke="#3d6b45" stroke-width="0.5"/>')
    else:                   # стена идёт вдоль Y
        sh.rect(cx - t / 2, cy - w /2, t, w, fill="#ffffff", stroke="none")
        sh.line(cx, cy - w / 2, cx + w * 0.85, cy - w / 2, "#5d6b62", 0.3)
        sh.path(f"M{cx + w * 0.85:.2f} {cy - w / 2:.2f} A{w * 0.85:.2f} {w * 0.85:.2f} 0 0 1 "
                f"{cx:.2f} {cy + w / 2 - w * 0.15:.2f}", "#8a9a8e", 0.25)
        if kind == "ext":
            sh.add(f'<path d="M{cx - 0.6:.2f} {cy - w / 2:.2f} L{cx + 0.6:.2f} {cy - w / 2:.2f} '
                   f'L{cx + 0.6:.2f} {cy + w / 2:.2f} L{cx - 0.6:.2f} {cy + w / 2:.2f} Z" '
                   f'fill="#ffffff" stroke="#3d6b45" stroke-width="0.5"/>')


def window_symbol(sh, cx, cy, w, orient):
    if orient == "h":
        sh.rect(cx - w / 2, cy - 0.1, w, 0.2, fill="#cfe3ee", stroke="#26312b", sw=0.3)
    else:
        sh.rect(cx - 0.1, cy - w / 2, 0.2, w, fill="#cfe3ee", stroke="#26312b", sw=0.3)


def stair_symbol(sh, lvl, x0, y0, run, width, up, n=15):
    """Лестница 3-го типа (НГ, сталь): марш вдоль X, ступени перпендикулярны маршу.
    15 подъёмов по 203 мм (от пола 1-го этажа ±0,000 до пола 2-го +3,05),
    14 ступеней по 250 мм — длина марша 3,50 м."""
    sh.rect(x0, y0, run, width, fill="#ffffff", stroke="#8a9a8e", sw=0.25)
    for i in range(1, n):
        sh.line(x0 + i * run / n, y0, x0 + i * run / n, y0 + width, "#8a9a8e", 0.18)
    if lvl == 1:
        sh.text(x0 + run / 2, y0 + width / 2 + 1.2, "Л", 3.4, "#5d6b62")
    ymid = y0 + width / 2
    if up:
        sh.path(f"M{x0 + run - 0.9:.2f} {ymid:.2f} L{x0 + run - 0.1:.2f} {ymid:.2f} "
                f"M{x0 + run - 0.5:.2f} {ymid - 0.45:.2f} L{x0 + run - 0.1:.2f} {ymid:.2f} "
                f"L{x0 + run - 0.5:.2f} {ymid + 0.45:.2f}", "#3d6b45", 0.4)
    else:
        sh.path(f"M{x0 + 0.9:.2f} {ymid:.2f} L{x0 + 0.1:.2f} {ymid:.2f} "
                f"M{x0 + 0.5:.2f} {ymid - 0.45:.2f} L{x0 + 0.1:.2f} {ymid:.2f} "
                f"L{x0 + 0.5:.2f} {ymid + 0.45:.2f}", "#3d6b45", 0.4)


def plan_sheet(level, rooms, fname, code, title):
    sh = Sheet(594, 420, 10, title, "Масштаб 1:100", code)
    ox, oy = 60, 110         # смещение здания в мм на листе
    s = sh.s

    def X(v):
        return ox + v * s

    def Y(v):
        return oy + (D - v) * s     # y=0 (юго-запад) — внизу листа

    # помещения: заливка и разбивка (подписи — после проёмов и лестницы)
    for num, nm, x0, y0, x1, y1 in rooms:
        sh.rect(X(x0), Y(y1), (x1 - x0) * s, (y1 - y0) * s,
                fill=FILL.get(KIND.get(num, "corr"), "#ffffff"),
                stroke="#26312b", sw=WALL * s)
    # 1-й этаж: перегородка между холлом 1.07 и лестничной зоной 1.12 снята —
    # единое пространство с открытой лестницей (СП 1.13130.2020, п. 4.4.7)
    if level == 1:
        sh.line(X(9.2), Y(7.4), X(12.8), Y(7.4), FILL["corr"], WALL * s)
    elif level == 2:
        # 2-й этаж: перегородка между коридором 2.10 и лестничной зоной 2.15 снята —
        # единое пространство (СП 1.13130.2020, п. 4.4.7; открытая лестница)
        sh.line(X(9.2), Y(7.4), X(16.6), Y(7.4), FILL["corr"], WALL * s)
    # проёмы: (уровень, тип, ориентация, координата стены, начало, ширина, подпись)
    for lvl, kind, orient, wall, start, w, _lbl in DOORS:
        if lvl != level:
            continue
        c = start + w / 2
        if orient == "h":
            door_symbol(sh, X(c), Y(wall), w * s, orient, kind)
        else:
            door_symbol(sh, X(wall), Y(c), w * s, orient, kind)
    # окна: (уровень, ориентация, стена, начало, ширина)
    for lvl, orient, wall, start, w, _lbl in WINDOWS:
        if lvl != level:
            continue
        c = start + w / 2
        if orient == "h":
            window_symbol(sh, X(c), Y(wall), w * s, orient)
        else:
            window_symbol(sh, X(wall), Y(c), w * s, orient)
    # лестница 3-го типа (НГ, сталь): марш вдоль северной стены узла,
    # подъём с запада на восток; на 2-м этаже — спуск и проём перекрытия
    x0, y0, run, wid, _ = STAIR[1:]
    stair_symbol(sh, level, X(x0), Y(y0 + wid), run * s, wid * s, level == STAIR[0])
    if level != STAIR[0]:
        vx0, vy0, vx1, vy1 = STAIR_VOID
        sh.rect(X(vx0), Y(vy1), (vx1 - vx0) * s, (vy1 - vy0) * s, fill="none",
                stroke="#8a9a8e", sw=0.3, dash="3 2")
        sh.text(X((vx0 + vx1) / 2), Y((vy0 + vy1) / 2), "проём\nперекрытия", 2.5, "#5d6b62")
    # подписи помещений — после проёмов и лестницы, чтобы их не перекрывать
    for num, nm, x0, y0, x1, y1 in rooms:
        cx, cy = X((x0 + x1) / 2), Y((y0 + y1) / 2)
        fs = 3.4 if (x1 - x0) * (y1 - y0) > 6 else 2.4
        sh.text(cx, cy + 1.2, num, fs, "#26312b", weight="bold")
        if (x1 - x0) * (y1 - y0) > 9:
            sh.text(cx, cy + 4.4, f"{area((num, nm, x0, y0, x1, y1)):.1f} м²", fs * 0.72, "#5d6b62")
    # обозначения эвакуационных выходов
    if level == 1:
        sh.text(X(1.0), Y(0) - 4.6, "Э1", 3.0, "#3d6b45", weight="bold")
        sh.text(X(15.45), Y(10.8) + 5.2, "Э2", 3.0, "#3d6b45", weight="bold")
    else:
        sh.text(X(8.95), Y(9.4) - 4.6, "Э1", 3.0, "#3d6b45", weight="bold")
        sh.text(X(16.95), Y(9.05), "Э2", 3.0, "#3d6b45", weight="bold")

    # размеры
    sh.dim_h(X(0), X(W), Y(0) + 14, "16 800", size=3.2)
    sh.dim_h(X(0), X(9.2), Y(0) + 9, "9 200", size=2.8)
    sh.dim_h(X(9.2), X(16.8), Y(0) + 9, "7 600", size=2.8)
    sh.dim_v(Y(0), Y(5.4), X(0) - 9, "5 400", size=3.2)
    sh.dim_v(Y(5.4), Y(10.8), X(0) - 9, "5 400", size=3.2)
    # высотные отметки
    if level == 1:
        sh.text(X(16.9), Y(10.8) + 6, "±0,00 — пол 1-го этажа", 3.0, "#5d6b62", anchor="start")
        sh.text(X(16.9), Y(10.8) + 10.5, "+3,05 — пол 2-го этажа", 3.0, "#5d6b62", anchor="start")
    else:
        sh.text(X(16.9), Y(10.8) + 6, "+3,05 — пол 2-го этажа", 3.0, "#5d6b62", anchor="start")
        sh.text(X(16.9), Y(10.8) + 10.5, "+5,65 — перекрытие (потолок)", 3.0, "#5d6b62",
                anchor="start")

    if level == 1:
        # навес-крыльцо перед юго-западным фасадом (1,8 м за пределами контура)
        sh.rect(X(0), Y(0) + 1.8 * s, 6.0 * s, 1.8 * s, fill="none", stroke="#8a9a8e",
                sw=0.35, dash="4 3")
        sh.text(X(3.0), Y(0) + 3.6 * s + 2.4, "навес-крыльцо 6,0×1,8", 2.6, "#5d6b62")
    # компас: север отклонён от вертикали на 36,5° (ось здания — азимут 310,3°)
    sh.north(X(W) + 34, Y(D) - 6, -36.5)
    sh.text(X(0), Y(D) - 26, "Внизу — юго-западный (главный) фасад, вверху — северо-восточный; "
                              "слева — юго-восточный торец, справа — северо-западный",
            2.8, "#5d6b62", anchor="start")
    # лестница в зрителе
    sh.text(X(0), 300, "Условные обозначения: окно · дверь · широкий проём · наружная дверь · "
                        "Л — лестница 3-го типа (НГ) · Э1, Э2 — эвакуационные выходы",
            2.8, "#5d6b62", anchor="start")
    return sh.save(fname)


# ── Разрезы ──────────────────────────────────────────────────────────────────
def section_transverse():
    """Разрез 1-1 (поперечный): сечение по короткой стороне 10,80 м.
    Конёк по оси здания, скаты 5,20 м, подъём 2,45 м (уклон 25°)."""
    sh = Sheet(594, 420, 20, "Разрез 1-1 (поперечный)", "Масштаб 1:50", "АР-04")
    s = sh.s
    ox, oy = 150, 260          # ось пола 1-го этажа
    ridge_y = D / 2            # ось конька, y = 5,40
    slope = ROOF_H / (ridge_y - 0.2)

    def X(v):                  # v — координата поперёк (y): 0 = юго-западный фасад
        return ox + v * s

    def Y(z):
        return oy - z * s

    # земля
    sh.line(X(-1.5), Y(0), X(D + 1.5), Y(0), "#8a9a8e", 0.6)
    for i in range(24):
        x = X(-1.2 + i * 0.62)
        sh.line(x, Y(0), x - 0.7, Y(-0.35), "#c9c2ae", 0.25)
    # фундамент: ростверк + сваи
    sh.rect(X(0.2), Y(-0.4), (D - 0.4) * s, 0.4 * s, fill="#e6e1d4", stroke="#26312b", sw=0.4)
    for y in (1.4, 4.2, 7.0, 9.4):
        sh.rect(X(y), Y(-1.5), 0.3 * s, 1.1 * s, fill="#e6e1d4", stroke="#26312b", sw=0.3)
    sh.text(X(D / 2), Y(-2.3), "ростверк 300×400 · сваи Ø150, шаг 2,5 м", 3.0, "#5d6b62")
    # наружные стены (до аттика) и фронтоны
    for y in (0.2, D - 0.2):
        sh.rect(X(y), Y(Z_ATTIC), 0.2 * s, Z_ATTIC * s, fill="#f5efe2", stroke="#26312b", sw=0.4)
    sh.path(f"M{X(0.2):.2f} {Y(Z_ATTIC):.2f} L{X(ridge_y):.2f} {Y(Z_RIDGE):.2f} "
            f"L{X(D - 0.2):.2f} {Y(Z_ATTIC):.2f}", "#f5efe2", 0.4)
    # несущая стена «хребет» по оси конька
    sh.rect(X(ridge_y - 0.1), Y(Z_ATTIC), 0.2 * s, Z_ATTIC * s, fill="#efe7d6",
            stroke="#26312b", sw=0.4)
    # перекрытия
    sh.rect(X(0.2), Y(Z_CEIL1), (D - 0.4) * s, FLR * s, fill="#d8d4c4", stroke="#26312b", sw=0.4)
    sh.rect(X(0.2), Y(Z_CEIL2), (D - 0.4) * s, FLR * s, fill="#d8d4c4", stroke="#26312b", sw=0.4)
    # стропильная система: скаты от конька к карнизу
    for side in (0, 1):
        y_eave = -0.3 if side == 0 else D + 0.3
        z_eave = Z_ATTIC - 0.5 * slope
        sh.path(f"M{X(ridge_y):.2f} {Y(Z_RIDGE):.2f} L{X(y_eave):.2f} {Y(z_eave):.2f}",
                "#4a4238", 1.6)
        for i in range(1, 8):
            t = i / 8
            yy = ridge_y + (y_eave - ridge_y) * t
            zz = Z_RIDGE + (z_eave - Z_RIDGE) * t
            sh.line(X(yy), Y(zz), X(yy), Y(zz - 0.25), "#8a9a8e", 0.25)
    sh.text(X(ridge_y + 2.6), Y(Z_RIDGE) - 2.0, "стропило 150×250, шаг 800; утеплитель 250",
            2.9, "#5d6b62")
    # окна: по одному проёму на этаж в наружных стенах
    for z in (0.9, Z_FLOOR2 + 0.9):
        for y in (0.2, D - 0.2):
            sh.rect(X(y) - 0.1 * s, Y(z + 1.2), 0.2 * s, 1.2 * s, fill="#cfe3ee",
                    stroke="#26312b", sw=0.3)
    # отметки
    for z, lbl in [(0, "±0,000"), (Z_CEIL1, "+2,800"), (Z_FLOOR2, "+3,050"),
                   (Z_CEIL2, "+5,650"), (Z_ATTIC, "+5,900"), (Z_RIDGE, "+8,350")]:
        sh.line(X(D + 0.6), Y(z), X(D + 3.6), Y(z), "#8a9a8e", 0.25)
        sh.text(X(D + 4.0), Y(z) + 1.0, lbl, 2.8, "#5d6b62", anchor="start")
    sh.dim_h(X(0), X(D), Y(0) + 24, "10 800", size=3.2)
    sh.dim_h(X(0), X(ridge_y), Y(0) + 18, "5 200", size=2.8)
    sh.dim_h(X(ridge_y), X(D), Y(0) + 18, "5 200", size=2.8)
    sh.text(X(0), Y(0) + 32, "Высота этажей 2,80 / 2,60 в чистоте · конёк +8,35 · "
                            "уклон 25° · перекрытие — балки 200×200, шаг 600, пролёт 5,20 м",
            2.8, "#5d6b62", anchor="start")
    sh.text(X(0), Y(0) + 36, "Стропильная система безраспорная; конёк опирается на несущую "
                            "осевую стену «хребта» по оси здания", 2.8, "#5d6b62", anchor="start")
    return sh.save("04-razrez-1-1.svg")


def section_longitudinal():
    """Продольный разрез 2-2: вдоль длинной оси 16,80 м.
    Конёк идёт вдоль оси здания — в разрезе видны фронтоны по торцам."""
    sh = Sheet(594, 420, 20, "Разрез 2-2 (продольный)", "Масштаб 1:50", "АР-05")
    s = sh.s
    ox, oy = 60, 260

    def X(v):
        return ox + v * s

    def Y(z):
        return oy - z * s

    # земля
    sh.line(X(-1.0), Y(0), X(W + 1.0), Y(0), "#8a9a8e", 0.6)
    for i in range(26):
        x = X(-0.9 + i * 0.68)
        sh.line(x, Y(0), x - 0.8, Y(-0.35), "#c9c2ae", 0.25)
    sh.rect(X(0), Y(-0.4), W * s, 0.4 * s, fill="#e6e1d4", stroke="#26312b", sw=0.4)
    # торцевые стены (фронтоны) — конёк вне плоскости разреза
    for x0, x1 in [(0, 0.2), (W - 0.2, W)]:
        sh.rect(X(x0), Y(Z_RIDGE), (x1 - x0) * s, Z_RIDGE * s, fill="#f5efe2",
                stroke="#26312b", sw=0.4)
    sh.line(X(0.2), Y(Z_RIDGE), X(W - 0.2), Y(Z_RIDGE), "#8a9a8e", 0.35, dash="6 4")
    sh.text(X(W / 2), Y(Z_RIDGE) - 2.2, "конёк (вне плоскости разреза) +8,35", 2.8,
            "#5d6b62")
    # перекрытия
    sh.rect(X(0.2), Y(Z_CEIL1), (W - 0.4) * s, FLR * s, fill="#d8d4c4", stroke="#26312b", sw=0.4)
    sh.rect(X(0.2), Y(Z_CEIL2), (W - 0.4) * s, FLR * s, fill="#d8d4c4", stroke="#26312b", sw=0.4)
    # лестница 3-го типа (НГ) — в северной части здания, показана схематично
    sx, run = 9.25, 3.5
    for i in range(14):
        xx = X(sx + i * run / 14)
        sh.line(xx, Y(0), xx, Y(Z_FLOOR2 - i * (Z_FLOOR2 / 14)), "#8a9a8e", 0.3, dash="3 2")
    sh.path(f"M{X(sx):.2f} {Y(0):.2f} L{X(sx + run):.2f} {Y(Z_FLOOR2):.2f}", "#8a9a8e", 0.5,
            dash="4 3")
    sh.text(X(sx + run / 2), Y(1.4), "лестница 3-го типа (НГ): 15 подъёмов по 203 мм, "
                                     "14 ступеней по 250 мм", 2.6, "#5d6b62")
    # отметки
    for z, lbl in [(0, "±0,000"), (Z_CEIL1, "+2,800"), (Z_FLOOR2, "+3,050"),
                   (Z_CEIL2, "+5,650"), (Z_ATTIC, "+5,900"), (Z_RIDGE, "+8,350")]:
        sh.line(X(W + 0.8), Y(z), X(W + 3.8), Y(z), "#8a9a8e", 0.25)
        sh.text(X(W + 4.2), Y(z) + 1.0, lbl, 2.8, "#5d6b62", anchor="start")
    sh.dim_h(X(0), X(W), Y(0) + 24, "16 800", size=3.2)
    sh.text(X(0), Y(0) + 32, "Длина здания 16,80 м · ширина 10,80 м · высота конька +8,35 м · "
                            "этажи 2,80 / 2,60 в чистоте", 2.8, "#5d6b62", anchor="start")
    sh.text(X(0), Y(0) + 36, "Перекрытие по коньковой оси не разрезное: пролёт балок 5,20 м "
                            "до несущей стены «хребта»", 2.8, "#5d6b62", anchor="start")
    return sh.save("05-razrez-2-2.svg")


# ── Фасады ───────────────────────────────────────────────────────────────────
def facade_sheet(facade, name, code, subtitle):
    """Фасады: 'jz' — юго-западный (главный, длинный), 'se' — северо-восточный (длинный),
    'jse' — юго-восточный торец (фронтон), 'sz' — северо-западный торец (фронтон)."""
    sh = Sheet(594, 420, 20, subtitle, "Масштаб 1:50", code)
    s = sh.s
    is_gable = facade in ("jse", "sz")
    span = D if is_gable else W          # длина фасада, м
    ox, oy = (140, 250) if is_gable else (70, 250)

    def X(v):
        return ox + v * s

    def Y(z):
        return oy - z * s

    def V(c):
        """Координата на фасаде от левого края листа, м — проекция КАК ВИДНО СНАРУЖИ.

        Для длинных фасадов c — координата x, для торцевых — координата y.
        Слева на листе: 'jz' — северо-западный торец, 'se' — юго-восточный,
        'jse' — южный (стык с главным фасадом), 'sz' — северный."""
        if facade == "jz":        # смотрим с юго-запада: слева — северо-западный торец
            return W - c
        if facade == "se":        # смотрим с северо-востока: слева — юго-восточный торец
            return c
        if facade == "jse":       # смотрим с юго-востока: слева — стык с главным фасадом
            return c
        return D - c             # "sz": смотрим с северо-запада: слева — северный торец

    z_eave = Z_ATTIC - 0.5 * (ROOF_H / (D / 2 - 0.2))
    # стена
    sh.rect(X(0), Y(Z_ATTIC), span * s, Z_ATTIC * s, fill="#f5efe2", stroke="#26312b", sw=0.5)
    if is_gable:
        sh.path(f"M{X(0):.2f} {Y(Z_ATTIC):.2f} L{X(span / 2):.2f} {Y(Z_RIDGE):.2f} "
                f"L{X(span):.2f} {Y(Z_ATTIC):.2f}", "#f5efe2", 0.5)
        sh.path(f"M{X(0):.2f} {Y(Z_ATTIC):.2f} L{X(span / 2):.2f} {Y(Z_RIDGE):.2f} "
                f"L{X(span):.2f} {Y(Z_ATTIC):.2f}", "#4a4238", 1.8)
        sh.text(X(span / 2), Y(Z_RIDGE) - 3.2, "конёк +8,35 (вдоль оси здания)", 2.8, "#5d6b62")
        sh.text(X(span / 2), Y(Z_ATTIC) + 3.0, "фронтон: стена по скату кровли", 2.8, "#5d6b62")
    else:
        # карниз (свес 0,5 м) над стеной
        sh.rect(X(-0.5), Y(Z_ATTIC), (span + 1.0) * s, (Z_ATTIC - z_eave) * s,
                fill="#efe7d6", stroke="#26312b", sw=0.35)
        sh.text(X(span / 2), Y(Z_ATTIC) + 3.0, "скат кровли 25°, свес 0,5 м; конёк вдоль оси здания",
                2.8, "#5d6b62")

    def win(v, z, w):
        sh.rect(X(v) - w * s / 2, Y(z + 1.2), w * s, 1.2 * s, fill="#cfe3ee",
                stroke="#26312b", sw=0.35)

    def door(v, z, w, ext=False):
        sh.rect(X(v) - w * s / 2, Y(z + 2.1), w * s, 2.1 * s,
                fill="#ffffff" if ext else "#a9803f",
                stroke="#3d6b45" if ext else "#26312b", sw=0.5 if ext else 0.35)

    # окна и двери длинных фасадов
    if not is_gable:
        wall = 0.2 if facade == "jz" else 10.6
        for lvl, orient, wl, start, w, _l in WINDOWS:
            if orient == "h" and abs(wl - wall) < 0.01:
                win(V(start + w / 2), 0.9 if lvl == 1 else Z_FLOOR2 + 0.9, w)
        for lvl, kind, orient, wl, start, w, _l in DOORS:
            if orient != "h" or abs(wl - wall) > 0.01:
                continue
            # любая дверь на фасаде стоит в наружной стене → рисуем как наружную
            door(V(start + w / 2), 0.0 if lvl == 1 else Z_FLOOR2, w, ext=True)
            if kind == "ext":
                sh.text(X(V(start + w / 2)), Y(0 if lvl == 1 else Z_FLOOR2) - 3.0,
                        "Эвак. выход" if facade == "se" else "главный вход", 2.6, "#3d6b45")
        if facade == "jz":
            # навес-крыльцо перед главным входом
            sh.rect(X(V(6.1)), Y(2.6), 5.9 * s, 0.12 * s, fill="#8a9a8e", stroke="none")
            sh.path(f"M{X(V(0.3)):.2f} {Y(2.6):.2f} L{X(V(0.3)):.2f} {Y(0):.2f} "
                    f"M{X(V(6.1)):.2f} {Y(2.6):.2f} L{X(V(6.1)):.2f} {Y(0):.2f}", "#8a9a8e", 0.4)
            sh.text(X(V(3.2)), Y(0) + 5.0, "навес-крыльцо 6,0 × 1,8 м", 2.7, "#5d6b62")
            sh.text(X(0), Y(0) + 9.0, "Слева — северо-западный торец, справа — юго-восточный",
                    2.6, "#5d6b62", anchor="start")
        else:
            sh.text(X(0), Y(0) + 9.0, "Слева — юго-восточный торец, справа — северо-западный",
                    2.6, "#5d6b62", anchor="start")
    elif facade == "jse":
        sh.text(X(span / 2), Y(0) + 9.0, "Слева — стык с главным (юго-западным) фасадом, "
                "справа — стык с северо-восточным фасадом", 2.6, "#5d6b62", anchor="start")
    elif facade == "sz":
        # наружная открытая металлическая лестница со 2-го этажа (СП 1.13130, п. 7.1.2):
        # верх у двери (y = 9,05), спуск вдоль торца на юг до y = 5,85
        v_top = V(OUT_STAIR_TOP_Y)
        v_bot = V(OUT_STAIR_BOT_Y)
        sh.path(f"M{X(v_top):.2f} {Y(Z_FLOOR2):.2f} L{X(v_bot):.2f} {Y(0):.2f}", "#26312b", 0.9)
        for i in range(1, 9):
            t = i / 9
            sh.line(X(v_top + (v_bot - v_top) * t), Y(Z_FLOOR2 * (1 - t)),
                    X(v_top + (v_bot - v_top) * t), Y(Z_FLOOR2 * (1 - t) - 0.25),
                    "#8a9a8e", 0.25)
        sh.path(f"M{X(v_top):.2f} {Y(Z_FLOOR2 + 1.0):.2f} L{X(v_bot):.2f} {Y(1.0):.2f}",
                "#8a9a8e", 0.4)
        sh.text(X(v_top) + 3.0, Y(2.2), "наружная лестница 2-го этажа (НГ, решётчатые ступени)",
                2.5, "#5d6b62", anchor="start")
        # эвакуационный выход 2-го этажа — проём в торцевой стене x = 16,6 (y = 8,6…9,5)
        door(V(9.05), Z_FLOOR2, 0.9, ext=True)
        sh.text(X(V(9.05)) + 2.5, Y(Z_FLOOR2) - 3.2, "Эвак. выход 2-го этажа", 2.6, "#3d6b45",
                anchor="start")
        sh.text(X(span / 2), Y(0) + 9.0, "Слева — северный торец, справа — южный", 2.6,
                "#5d6b62", anchor="start")

    for z, lbl in [(0, "±0,000"), (Z_FLOOR2, "+3,050"), (Z_ATTIC, "+5,900")]:
        sh.line(X(span + 0.8), Y(z), X(span + 3.8), Y(z), "#8a9a8e", 0.25)
        sh.text(X(span + 4.2), Y(z) + 1.0, lbl, 2.8, "#5d6b62", anchor="start")
    sh.dim_h(X(0), X(span), Y(0) + 20, f"{int(span * 1000)}", size=3.2)
    sh.text(X(0), Y(0) + 27, subtitle + " · этажи 2,80 / 2,60 в чистоте", 2.8, "#5d6b62",
            anchor="start")
    return sh.save(name)


# ── План кровли ─────────────────────────────────────────────────────────────
def roof_plan():
    sh = Sheet(594, 420, 10, "План кровли", "Масштаб 1:100", "АР-06")
    s = sh.s
    ox, oy = 70, 60

    def X(v):
        return ox + v * s

    def Y(v):
        return oy + v * s

    # скаты
    sh.rect(X(0), Y(0), W * s, D * s, fill="#ffffff", stroke="#26312b", sw=0.5)
    sh.line(X(0), Y(D / 2), X(W), Y(D / 2), "#4a4238", 1.2)
    sh.text(X(W / 2), Y(D / 2) + 4, "конёк", 3.0, "#5d6b62")
    # стропила
    for i in range(21):
        x = X(0.8 + i * 0.8)
        sh.line(x, Y(0.3), x, Y(D / 2), "#8a9a8e", 0.25)
        sh.line(x, Y(D / 2), x, Y(D - 0.3), "#8a9a8e", 0.25)
    # свесы
    sh.rect(X(0) - 0.5 * s, Y(0) - 0.5 * s, W * s + s, D * s + s, fill="none",
            stroke="#8a9a8e", sw=0.35, dash="4 3")
    sh.text(X(W / 2), Y(0) - 2.6, "свес 500 мм", 2.8, "#5d6b62")
    # служебные отметки
    sh.text(X(W + 2), Y(0), "середина прогона", 2.6, "#5d6b62", anchor="start")
    sh.dim_v(Y(0), Y(D), X(0) - 12, "10 800", size=3.0)
    sh.dim_h(X(0), X(W), Y(D) + 12, "16 800", size=3.0)
    sh.text(X(0), Y(D) + 22, "Стропильная система безраспорная: стропила 150×250, шаг 800 мм; "
                             "мауэрлаты 150×150; затяжка 50×150; утеплитель 250 мм",
            2.8, "#5d6b62", anchor="start")
    sh.text(X(0), Y(D) + 27, "Конёк по оси здания (y = 5,40 м); скат 5,20 м + свес 0,50 м, "
                             "уклон 25°; коньковый прогон опирается на стену «хребта»",
            2.8, "#5d6b62", anchor="start")
    return sh.save("06-plan-krovli.svg")


# ── Генплан участка ──────────────────────────────────────────────────────────
def genplan():
    sh = Sheet(594, 420, 5, "Генплан участка (посадка)", "Масштаб 1:200 · МСК-69 зона 1", "АР-01")
    s = sh.s
    ox, oy = 120, 60

    def U(u):
        return ox + u * s

    def V(v):
        return oy + (19.8 - v) * s

    # граница участка
    pts = [(U(u), V(v)) for u, v in PLOT_CORNERS_UV]
    d = " ".join(f"{'M' if i == 0 else 'L'}{p[0]:.2f} {p[1]:.2f}" for i, p in enumerate(pts))
    sh.path(d + " Z", "#26312b", 0.6)
    # зона с особыми условиями (условно, по КПТ) — полоса вдоль северо-восточной границы
    sh.rect(U(0), V(21.4), 24.4 * s, 1.8 * s, fill="none", stroke="#3d6b45", sw=0.35,
            dash="6 4")
    sh.text(U(0.4), V(22.4), "зона с особыми условиями — вдоль дороги (по КПТ)", 2.4,
            "#3d6b45", anchor="start")
    # здание
    sh.rect(U(B_OFF_U), V(B_OFF_V + D), W * s, D * s, fill="#f5efe2", stroke="#26312b", sw=0.6)
    # навес-крыльцо
    sh.rect(U(B_OFF_U), V(B_OFF_V + 0) + 1.8 * s, 6.0 * s, 1.8 * s, fill="none",
            stroke="#8a9a8e", sw=0.35, dash="3 2")
    # отступы от границы участка
    sh.rect(U(B_OFF_U), V(B_OFF_V + D), W * s, D * s, fill="none", stroke="#c07f2a",
            sw=0.3, dash="3 2")
    # подъезд пожарных автомобилей — с улицы по северной границе (5,0 м)
    sh.rect(U(B_OFF_U), V(19.8), W * s, 5.0 * s, fill="none", stroke="#8a9a8e",
            sw=0.35, dash="5 3")
    sh.text(U(3.2), V(18.4), "подъезд пожарных автомобилей — с улицы, 5,0 м "
                             "(СП 4.13130.2013, п. 8.1.6)", 2.6, "#5d6b62")
    # наружная открытая лестница 2-го этажа (северо-западный торец):
    # полоса 1,0 × 3,2 м у торца, спуск от двери (y = 8,6…9,5) на юг, к грунту
    st_u = B_OFF_U + W
    sh.rect(U(st_u), V(B_OFF_V + OUT_STAIR_TOP_Y), OUT_STAIR_W * s, OUT_STAIR_RUN * s,
            fill="none", stroke="#3d6b45", sw=0.35, dash="3 2")
    sh.path(f"M{U(st_u + OUT_STAIR_W / 2):.2f} {V(B_OFF_V + OUT_STAIR_TOP_Y):.2f} "
            f"L{U(st_u + OUT_STAIR_W / 2):.2f} {V(B_OFF_V + OUT_STAIR_BOT_Y):.2f}",
            "#3d6b45", 0.7)
    sh.path(f"M{U(st_u + OUT_STAIR_W / 2 - 0.35):.2f} {V(B_OFF_V + OUT_STAIR_BOT_Y - 0.45):.2f} "
            f"L{U(st_u + OUT_STAIR_W / 2):.2f} {V(B_OFF_V + OUT_STAIR_BOT_Y):.2f} "
            f"L{U(st_u + OUT_STAIR_W / 2 + 0.35):.2f} {V(B_OFF_V + OUT_STAIR_BOT_Y - 0.45):.2f}",
            "#3d6b45", 0.7)
    sh.text(U(st_u + OUT_STAIR_W + 0.4), V(B_OFF_V + 7.5),
            "наружная лестница\n2-го этажа (спуск)", 2.3, "#3d6b45", anchor="start")
    # эвакуационный выход 1-го этажа (северо-восточный фасад) — стрелка к улице
    sh.path(f"M{U(B_OFF_U + 15.95):.2f} {V(B_OFF_V + 10.6):.2f} "
            f"L{U(B_OFF_U + 15.95):.2f} {V(19.3):.2f}", "#3d6b45", 0.8)
    sh.path(f"M{U(B_OFF_U + 15.6):.2f} {V(18.7):.2f} L{U(B_OFF_U + 15.45):.2f} {V(19.3):.2f} "
            f"L{U(B_OFF_U + 15.8):.2f} {V(18.7):.2f}", "#3d6b45", 0.8)
    # хозяйственные элементы
    sh.circle(U(22.0), V(17.6), 1.1, "#dcebf5", "#26312b", 0.35)
    sh.text(U(22.0), V(17.6) - 2.2, "септик 2 камеры", 2.4, "#5d6b62")
    # водозабор — на усадьбе (190 м) или из сети посёлка: на ЗУ скважина не размещается
    sh.text(U(20.6), V(16.0) - 1.6, "водозабор — с усадьбы / из сети", 2.3, "#5d6b62",
            anchor="start")
    sh.rect(U(20.4), V(6.0), 2.0 * s, 2.0 * s, fill="none", stroke="#26312b", sw=0.35)
    sh.text(U(22.6), V(6.0) - 1.6, "электрощит ВРУ", 2.4, "#5d6b62")
    # въезд
    sh.path(f"M{U(0):.2f} {V(6.0):.2f} L{U(-3.0):.2f} {V(6.0):.2f}", "#3d6b45", 0.8)
    sh.text(U(-2.6), V(6.0) - 1.5, "въезд с дороги (юго-восток)", 2.6, "#3d6b45", anchor="end")
    # координаты характерных точек
    for i, (x, y) in enumerate(PLOT_CORNERS_XY, 1):
        u, v = PLOT_CORNERS_UV[i - 1]
        sh.circle(U(u), V(v), 1.1, "#c07f2a", "#26312b", 0.3)
        sh.text(U(u) + 2.0, V(v) - 2.0, f"{i}", 3.0, "#c07f2a", anchor="start", weight="bold")
        sh.text(U(u) + 2.0, V(v) + 2.4, f"X={x:.2f} Y={y:.2f}", 2.3, "#5d6b62", anchor="start")
    # компас: север — 49,7° от оси u (ось u: азимут 310,3°)
    sh.north(U(22.2), V(3.6), 40.2, size=16)
    # размеры участка
    sh.dim_h(U(0), U(24.4), V(0) + 7, "24 400", size=3.0)
    sh.dim_v(V(0), V(19.8), U(0) - 7, "19 800", size=3.0)
    # экспозиция
    sh.text(U(0), V(-3.6), "Главный фасад — юго-запад (к усадьбе и Лесной улице); "
                          "окна спален и апартаментов — на юг и восток", 2.8, "#5d6b62",
            anchor="start")
    sh.text(U(0), V(-6.2), "Участок 500 м² · пятно здания 181,4 м² (36,3 %) · отступы: "
                          "юг 4,0 · север 5,0 · запад 3,0 · восток 4,6 м · КПТ: ЖЗ-1, между двумя дорогами",
            2.8, "#5d6b62", anchor="start")
    sh.text(U(0), V(-8.8), "Скважина на ЗУ не размещается: расстояние до септика < 20 м "
                          "(СанПиН 2.1.3680-21). Водозабор — с усадьбы или из сети посёлка",
            2.6, "#a9803f", anchor="start")
    return sh.save("01-genplan-uchastka.svg")


# ── Узлы ─────────────────────────────────────────────────────────────────────
def node_sheet():
    sh = Sheet(594, 420, 100, "Узлы конструктивные", "Масштаб 1:10 / 1:5", "КЖ-07")
    s = sh.s

    def box(x0, y0, title):
        sh.rect(x0, y0, 240, 120, fill="#ffffff", stroke="#26312b", sw=0.5)
        sh.text(x0 + 4, y0 + 7, title, 3.4, "#26312b", anchor="start", weight="bold")

    # Узел 1 — пол по лагам
    box(20, 30, "Узел 1. Пол первого этажа по лагам")
    x, y = 30, 120
    sh.rect(x, y - 6, 60, 6, fill="#d8d4c4", stroke="#26312b", sw=0.4)      # доска 40
    sh.text(x + 68, y - 2, "доска 40 мм", 2.6, "#5d6b62", anchor="start")
    sh.rect(x, y - 12, 60, 6, fill="#f0d0a0", stroke="#26312b", sw=0.4)      # минвата 200
    sh.text(x + 68, y - 8, "минвата 200 мм", 2.6, "#5d6b62", anchor="start")
    sh.rect(x, y - 20, 60, 3, fill="#cfe3ee", stroke="#26312b", sw=0.4)      # OSB
    sh.text(x + 68, y - 18, "OSB 18 мм (снизу)", 2.6, "#5d6b62", anchor="start")
    sh.rect(x, y - 32, 60, 12, fill="#f5efe2", stroke="#26312b", sw=0.4)     # лага 200×200
    sh.text(x + 68, y - 26, "лага 200×200, шаг 600 мм", 2.6, "#5d6b62", anchor="start")
    sh.rect(x, y - 40, 60, 8, fill="#e6e1d4", stroke="#26312b", sw=0.4)      # грунт/подсыпка
    sh.text(x + 68, y - 36, "песчаная подсыпка 100 мм по геотекстилю", 2.6, "#5d6b62", anchor="start")
    sh.text(x, y - 50, "СНиП/СП не требуют; назначение — теплотехнический и влажностный режим "
                        "пола над неотапливаемым подпольем", 2.4, "#5d6b62", anchor="start")

    # Узел 2 — стена (наружный контур)
    box(300, 30, "Узел 2. Наружная стена (снаружи внутрь)")
    x, y = 310, 120
    sh.rect(x, y - 60, 14, 60, fill="#a9803f", stroke="#26312b", sw=0.4)     # планкен
    sh.text(x + 20, y - 56, "планкен 20 мм + вентзазор 25 мм", 2.6, "#5d6b62", anchor="start")
    sh.rect(x + 18, y - 60, 3, 60, fill="#ffffff", stroke="#8a9a8e", sw=0.3)
    sh.rect(x + 21, y - 60, 20, 60, fill="#f0d0a0", stroke="#26312b", sw=0.4)  # минвата
    sh.text(x + 48, y - 56, "минвата 200 мм", 2.6, "#5d6b62", anchor="start")
    sh.rect(x + 41, y - 60, 3, 60, fill="#cfe3ee", stroke="#26312b", sw=0.4)   # OSB
    sh.text(x + 48, y - 50, "OSB 12 мм (наружу)", 2.4, "#5d6b62", anchor="start")
    sh.rect(x + 44, y - 60, 3, 60, fill="#f5efe2", stroke="#26312b", sw=0.4)   # стойка 150
    sh.text(x + 48, y - 44, "стойка 150×150, шаг 600 мм", 2.4, "#5d6b62", anchor="start")
    sh.rect(x + 47, y - 60, 3, 60, fill="#cfe3ee", stroke="#26312b", sw=0.4)   # OSB внутрь
    sh.text(x + 58, y - 38, "OSB 12 мм (внутрь)", 2.4, "#5d6b62", anchor="start")

    # Узел 3 — стропильный узел
    box(20, 180, "Узел 3. Стропильный узел (конёк)")
    x, y = 30, 280
    sh.path(f"M{x} {y} L{x + 60} {y - 40} L{x + 120} {y}", "#26312b", 0.8)
    sh.rect(x + 54, y - 42, 12, 14, fill="#f5efe2", stroke="#26312b", sw=0.4)
    sh.text(x + 128, y - 38, "конёк: прогон 150×150 на стене «хребта»", 2.6, "#5d6b62",
            anchor="start")
    sh.rect(x + 10, y - 8, 56, 8, fill="#f5efe2", stroke="#26312b", sw=0.4)
    sh.text(x + 10, y + 6, "стропило 150×250, шаг 800; мауэрлат 150×150 на гидроизоляции",
            2.4, "#5d6b62", anchor="start")

    # Узел 4 — лестница 3-го типа (негорючая) у глухой стены
    box(300, 180, "Узел 4. Лестница 3-го типа (НГ, сталь)")
    x, y = 310, 280
    sh.rect(x, y - 96, 10, 96, fill="#f5efe2", stroke="#26312b", sw=0.4)
    sh.text(x + 14, y - 92, "глухая стена узла: негорючая обшивка", 2.5, "#5d6b62",
            anchor="start")
    for i in range(14):
        sh.line(x + 18 + i * 6.6, y - 8 - i * 5.4, x + 24.6 + i * 6.6, y - 8 - i * 5.4,
                "#26312b", 0.3)
    sh.path(f"M{x + 18} {y - 8} L{x + 18 + 13 * 6.6} {y - 8 - 13 * 5.4}", "#26312b", 0.8)
    sh.path(f"M{x + 18} {y - 18} L{x + 18 + 13 * 6.6} {y - 18 - 13 * 5.4}", "#3d6b45", 0.5)
    sh.text(x + 18, y + 4, "15 подъёмов по 203 мм, 14 ступеней по 250 мм, марш 1,2 м, "
                            "ограждение 1,2 м с поручнями", 2.5, "#5d6b62", anchor="start")
    sh.text(x + 18, y + 10, "СП 1.13130.2020: п. 4.4.1 (ширина марша), п. 4.4.7 (НГ, у глухой стены)",
            2.4, "#5d6b62", anchor="start")
    return sh.save("07-uzly-konstruktivnye.svg")


# ── Инженерные схемы ────────────────────────────────────────────────────────
def schemes():
    made = []
    # Отопление и вентиляция
    sh = Sheet(594, 420, 10, "Схема отопления и вентиляции", "Масштаб 1:100", "ОВ-01")
    s = 10
    ox, oy = 60, 60

    def X(v):
        return ox + v * s

    def Y(v):
        return oy + v * s
    sh.rect(X(0), Y(0), W * s, D * s, fill="#ffffff", stroke="#26312b", sw=0.6)
    # тёплые полы (пунктир) по контуру
    sh.rect(X(2.4), Y(0.2), (9.2 - 2.4) * s, (5.4 - 0.2) * s, fill="none",
            stroke="#c07f2a", sw=0.3, dash="3 2")
    sh.text(X(5.8), Y(4.6), "тёплый пол: кухня-гостиная", 2.6, "#c07f2a")
    # контур радиаторов
    for x in (1.0, 3.4, 6.0, 8.0, 10.6, 12.4, 15.0):
        sh.rect(X(x), Y(0.2), 0.9 * s, 0.12 * s, fill="#c07f2a", stroke="#26312b", sw=0.25)
        sh.rect(X(x), Y(10.4), 0.9 * s, 0.12 * s, fill="#c07f2a", stroke="#26312b", sw=0.25)
    # электрокотел и бойлер — помещение 1.08 (тепловое хозяйство)
    sh.rect(X(0.2), Y(7.4), 2.4 * s, 3.2 * s, fill="#fdf0e4", stroke="#26312b", sw=0.5)
    sh.rect(X(0.5), Y(7.7), 1.8 * s, 1.1 * s, fill="#ffffff", stroke="#26312b", sw=0.4)
    sh.text(X(1.4), Y(8.4), "электрокотел 15–18 кВт", 2.3, "#26312b")
    sh.rect(X(0.5), Y(9.1), 1.8 * s, 0.8 * s, fill="#dcebf5", stroke="#26312b", sw=0.4)
    sh.text(X(1.4), Y(9.7), "бойлер ГВС 200 л", 2.3, "#5d6b62")
    sh.text(X(1.4), Y(10.9), "1.08 тепловое хозяйство", 2.3, "#5d6b62")
    sh.path(f"M{X(1.4)} {Y(7.4)} L{X(1.4)} {Y(0.4)}", "#c07f2a", 0.6)
    sh.text(X(2.8), Y(3.4), "контур отопления 1-го этажа", 2.4, "#c07f2a", anchor="start")
    # вентиляция
    for x in (3.0, 8.4, 15.6):
        sh.circle(X(x), Y(9.8), 0.35 * s, "#dcebf5", "#26312b", 0.3)
    sh.text(X(9.0), Y(10.6), "вытяжка: с/у, постирочная, кухня", 2.6, "#5d6b62", anchor="start")
    sh.text(X(0), Y(D) + 10, "Отопление: электрокотел 15–18 кВт (теплопотери ≈12 кВт) + "
                              "бойлер ГВС 200 л — без дымохода и запаса топлива",
            2.7, "#5d6b62", anchor="start")
    sh.text(X(0), Y(D) + 14, "Контуры: тёплые полы (кухня-гостиная, санузлы) и радиаторы под "
                              "окнами; отдельный контур 2-го этажа", 2.7, "#5d6b62", anchor="start")
    sh.text(X(0), Y(D) + 18, "Вентиляция: естественная приточная через окна, вытяжная в точках "
                              "1-го этажа (обратный клапан)", 2.7, "#5d6b62", anchor="start")
    made.append(sh.save("08-shema-otopleniya.svg"))

    # Водоснабжение и канализация
    sh = Sheet(594, 420, 10, "Схема водоснабжения и канализации", "Масштаб 1:100", "ВК-01")
    s = 10
    ox, oy = 60, 60
    sh.rect(ox, oy, W * s, D * s, fill="#ffffff", stroke="#26312b", sw=0.6)
    # водозабор — с усадьбы (190 м) или из сети посёлка: на ЗУ скважина не размещается
    sh.rect(ox + 20.0 * s, oy + 13.2 * s, 2.8 * s, 1.4 * s, fill="none", stroke="#8a9a8e",
            sw=0.35, dash="4 3")
    sh.text(ox + 21.4 * s, oy + 12.4 * s, "водозабор — с усадьбы / из сети", 2.4, "#5d6b62")
    sh.path(f"M{ox + 20.0 * s} {oy + 13.9 * s} L{ox + 1.6 * s} {oy + 13.9 * s} "
            f"L{ox + 1.6 * s} {oy + 10.4 * s}", "#3d6b45", 0.7)
    # насосная станция и бойлер — 1.08 (тепловое хозяйство)
    sh.rect(ox + 0.4 * s, oy + 9.2 * s, 2.0 * s, 1.1 * s, fill="#eef3ec", stroke="#26312b", sw=0.4)
    sh.text(ox + 1.4 * s, oy + 10.6 * s, "насосная станция", 2.4, "#5d6b62")
    sh.rect(ox + 0.4 * s, oy + 7.7 * s, 2.0 * s, 1.1 * s, fill="#eef3ec", stroke="#26312b", sw=0.4)
    sh.text(ox + 1.4 * s, oy + 8.9 * s, "бойлер 200 л", 2.4, "#5d6b62")
    # разводка ХГВ/ХВС от бойлера (1.08)
    sh.path(f"M{ox + 2.4 * s} {oy + 8.2 * s} L{ox + 2.4 * s} {oy + 1.0 * s}", "#3d6b45", 0.7)
    sh.text(ox + 2.8 * s, oy + 1.6 * s, "ХВС/ГВС: 1-й этаж", 2.5, "#3d6b45", anchor="start")
    # канализация
    sh.path(f"M{ox + 16.0 * s} {oy + 1.0 * s} L{ox + 16.0 * s} {oy + 12.0 * s} "
            f"L{ox + 21.5 * s} {oy + 12.0 * s}", "#a9803f", 0.7)
    sh.circle(ox + 21.5 * s, oy + 10.4 * s, 1.2 * s, "#f1ede1", "#26312b", 0.35)
    sh.text(ox + 21.5 * s, oy + 9.4 * s, "септик 2 камеры", 2.5, "#5d6b62")
    sh.text(ox, oy + D * s + 8, "Канализация Ø110: санузлы, постирочная, кухня → септик; "
                                 "вент стояки на кровлю", 2.7, "#5d6b62", anchor="start")
    made.append(sh.save("09-shema-vk.svg"))

    # Электрика — однолинейная
    sh = Sheet(594, 420, 10, "Схема электроснабжения (однолинейная)", "Схема", "ЭОМ-01")
    x0, y0 = 40, 40
    sh.rect(x0, y0, 90, 40, fill="#f5efe2", stroke="#26312b", sw=0.6)
    sh.text(x0 + 45, y0 + 18, "сеть 0,4 кВ", 3.2, "#26312b")
    sh.text(x0 + 45, y0 + 24, "щит ВРУ 25 кВт", 2.6, "#5d6b62")
    sh.path(f"M{x0 + 90} {y0 + 20} L{x0 + 150} {y0 + 20}", "#26312b", 0.7)
    for i, (nm, sub) in enumerate([("ЩЭ-1", "тепловое хозяйство, склад, 1-й этаж"),
                                    ("ЩЭ-2", "холл, кухня, с/у"),
                                    ("ЩЭ-3", "2-й этаж, спальни, апартаменты")]):
        yy = y0 + 90 + i * 60
        sh.rect(x0 + 150, yy, 110, 44, fill="#ffffff", stroke="#26312b", sw=0.5)
        sh.text(x0 + 205, yy + 16, nm, 3.2, "#26312b")
        sh.text(x0 + 205, yy + 24, sub, 2.4, "#5d6b62")
        sh.path(f"M{x0 + 150} {y0 + 20} L{x0 + 140} {y0 + 20} L{x0 + 140} {yy + 22} "
                f"L{x0 + 150} {yy + 22}", "#26312b", 0.5)
        sh.rect(x0 + 268, yy + 14, 14, 16, fill="#ffffff", stroke="#26312b", sw=0.4)
        sh.text(x0 + 275, yy + 34, "УЗО 30 мА", 2.2, "#5d6b62")
    sh.text(x0, y0 + 300, "Освещение 30 светильников · 40 розеток · УЗО 30 мА на влажные зоны · "
                          "заземление и молниезащита (категория III — уточнить)",
            2.8, "#5d6b62", anchor="start")
    sh.text(x0, y0 + 306, "Электрокотел 15–18 кВт — отдельная линия от ВРУ; установленная "
                          "мощность ≈23 кВт, ввод 25 кВт (увеличение — согласование с сетью)",
            2.8, "#5d6b62", anchor="start")
    made.append(sh.save("10-shema-eom.svg"))
    return made


def s_of(sh):
    return sh.s


# ── main ─────────────────────────────────────────────────────────────────────
def main():
    check_openings()
    os.makedirs(OUT, exist_ok=True)
    made = []
    made.append(plan_sheet(1, LEVEL1, "02-plan-1-etazha.svg", "АР-02", "Стафф-хаус «Рунская» · План 1-го этажа"))
    made.append(plan_sheet(2, LEVEL2, "03-plan-2-etazha.svg", "АР-03", "Стафф-хаус «Рунская» · План 2-го этажа"))
    made.append(genplan())
    made.append(section_transverse())
    made.append(section_longitudinal())
    made.append(facade_sheet("jz", "07-fasad-yugo-zapadnyy.svg", "АР-07",
                              "Фасад юго-западный (главный)"))
    made.append(facade_sheet("se", "08-fasad-severo-vostochnyy.svg", "АР-08",
                              "Фасад северо-восточный"))
    made.append(facade_sheet("jse", "09-fasad-torec-yugo-vostochnyy.svg", "АР-09",
                              "Фасад торцевой юго-восточный"))
    made.append(facade_sheet("sz", "10-fasad-torec-severo-zapadnyy.svg", "АР-10",
                              "Фасад торцевой северо-западный"))
    made.append(roof_plan())
    made.append(node_sheet())
    made.extend(schemes())
    for p in made:
        print("→", os.path.relpath(p, ROOT))


if __name__ == "__main__":
    main()
