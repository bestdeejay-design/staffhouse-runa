#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Пересчёт ведомости пиломатериала и площадей отделки по модели здания.

Источник истины — scripts/staffhouse_drawings.py (модель здания и её проёмы).
Методика ведомости сохранена (раздел 6, п. 2.1 «Расчётные базы»), входные
данные пересчитаны по модели после снятия внутренних перегородок 29.12.2026.

Запуск: python3 scripts/staffhouse_calc.py
"""

import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, "scripts", "staffhouse_drawings.py")

spec = importlib.util.spec_from_file_location("shm", MODEL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

EPS = 1e-6
H = {1: m.H1, 2: m.H2}          # высота этажа в чистоте, м

# Снятые перегородки (решение владельца 29.12.2026): (уровень, ориентация, стена, x0, x1)
REMOVED = [
    (1, "h", 7.4, 9.2, 12.8),   # холл 1.07 ↔ холл и лестница 1.12 — 3,6 м
    (2, "h", 7.4, 9.2, 16.6),   # холл 2.10 ↔ холл (Л) и лестница 2.15 — 7,4 м
]
# Цены рынка, тыс ₽/м³ (раздел 6, п. 5): материал → (мин, макс)
PRICE = {
    "200x200": (20, 28),
    "100x50": (16, 24),
    "40x150": (13, 18),
    "25x100": (14, 20),
    "150x250": (21, 30),
    "строг": (17, 25),
}


def is_perim(orient, wall):
    if orient == "h":
        return abs(wall - 0.2) < EPS or abs(wall - (m.D - 0.2)) < EPS
    return abs(wall - 0.2) < EPS or abs(wall - (m.W - 0.2)) < EPS


def partition_edges(rooms):
    """Внутренние перегородки: (orient, wall, a, b, len) — объединение общих рёбер."""
    from collections import defaultdict
    hx, vy = defaultdict(list), defaultdict(list)
    for _num, _nm, x0, y0, x1, y1 in rooms:
        for yy, a, b in ((y0, x0, x1), (y1, x0, x1)):
            if not is_perim("h", round(yy, 3)):
                hx[round(yy, 3)].append((a, b))
        for xx, a, b in ((x0, y0, y1), (x1, y0, y1)):
            if not is_perim("v", round(xx, 3)):
                vy[round(xx, 3)].append((a, b))
    out = []
    for orient, table in (("h", hx), ("v", vy)):
        for wall, segs in table.items():
            merged = []
            for a, b in sorted(segs):
                if merged and a <= merged[-1][1] + EPS:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            for a, b in merged:
                out.append((orient, wall, a, b, b - a))
    return out


def cut_removed(orient, wall, a, b):
    parts = [(a, b)]
    for _lvl, o, w, x0, x1 in REMOVED:
        if o != orient or abs(w - wall) > EPS:
            continue
        lo, hi = min(x0, x1), max(x0, x1)
        new = []
        for pa, pb in parts:
            if pb <= lo or pa >= hi:
                new.append((pa, pb))
                continue
            if pa < lo:
                new.append((pa, lo))
            if pb > hi:
                new.append((hi, pb))
        parts = new
    return [(pa, pb) for pa, pb in parts if pb - pa > 1e-4]


def openings(level):
    return [(o, round(w, 3), s, wd, k) for _l, k, o, w, s, wd, _lb in m.DOORS if _l == level]


def windows(level):
    return [(o, round(w, 3), s, wd) for _l, o, w, s, wd, _lb in m.WINDOWS if _l == level]


def partition_length(level, rooms):
    """(длина до снятия, длина после снятия, сумма периметров помещений)."""
    edges = partition_edges(rooms)
    before = sum(e[4] for e in edges)
    after = sum(sum(pb - pa for pa, pb in cut_removed(e[0], e[1], e[2], e[3])) for e in edges)
    per_sum = sum(2 * ((x1 - x0) + (y1 - y0)) for _n, _nm, x0, y0, x1, y1 in rooms)
    return before, after, per_sum


def part_openings(level):
    """Проёмы в перегородках: (ширина, есть полотно)."""
    return [(wd, k) for o, w, s, wd, k in openings(level) if not is_perim(o, w)]


def main():
    out = []
    P = out.append
    P("ПАРАМЕТРЫ: W=%s D=%s H1=%s H2=%s" % (m.W, m.D, m.H1, m.H2))
    P("")

    # ── 1. Перегородки ──────────────────────────────────────────────────────
    data = {}
    for lvl, rooms in ((1, m.LEVEL1), (2, m.LEVEL2)):
        before, after, per_sum = partition_length(lvl, rooms)
        data[lvl] = dict(before=before, after=after, per_sum=per_sum)
        P("Уровень %d: Σ периметров помещений %.1f м; (%.1f − 53,6) ÷ 2 = %.1f м; "
          "после снятия перегородок — %.1f м" % (lvl, per_sum, per_sum, before, after))
    P("")

    # ── 2. Стойки перегородок 100×50 ───────────────────────────────────────
    for lvl in (1, 2):
        L = data[lvl]["after"]
        ops = part_openings(lvl)
        n_open = len(ops)
        n = round(L / 0.6) + 2 * n_open
        v = n * H[lvl] * 0.005
        data[lvl].update(n_st=n, v_st=v, n_open=n_open)
        P("Стойки перегородок %d-го этажа: %.1f ÷ 0,6 = %d + 2 × %d проёмов = %d шт × %.2f × 0,005 = %.3f м³"
          % (lvl, L, round(L / 0.6), n_open, n, H[lvl], v))
    P("")

    # ── 3. Стойки наружных стен 200×200 ─────────────────────────────────────
    for lvl in (1, 2):
        n_ext = sum(1 for o, w, s, wd, k in openings(lvl) if is_perim(o, w))
        n_win = len(windows(lvl))
        n = round(54.4 / 0.6) + 2 + n_ext + n_win
        v = n * (2.80 if lvl == 1 else 2.70) * 0.040
        data[lvl].update(n_ext_st=n, v_ext_st=v)
        P("Стойки наружных стен %d-го этажа: 54,4 ÷ 0,6 = 91 + 2 угловые + %d (наружные двери) + %d (окна) = %d шт → %.3f м³"
          % (lvl, n_ext, n_win, n, v))
    P("")

    # ── 4. Обвязка перегородок ─────────────────────────────────────────────
    for lvl in (1, 2):
        data[lvl]["v_ob"] = data[lvl]["after"] * 2 * 0.005
        P("Обвязка перегородок %d-го этажа: %.1f × 2 × 0,005 = %.3f м³"
          % (lvl, data[lvl]["after"], data[lvl]["v_ob"]))
    P("")

    # ── 5. Перемычки: проём + 0,20 м опирания ──────────────────────────────
    for lvl in (1, 2):
        ext_m = 0.0
        ext_n = 0
        int_m = 0.0
        int_n = 0
        for o, w, s, wd, k in openings(lvl):
            L = wd + 0.2
            if is_perim(o, w):
                ext_m += L
                ext_n += 1
            else:
                int_m += L
                int_n += 1
        win_m = sum(wd + 0.2 for _o, _w, _s, wd in windows(lvl))
        win_n = len(windows(lvl))
        ext_m += win_m
        ext_n += win_n
        v = ext_m * 0.040 + int_m * 0.005
        data[lvl].update(v_lint=v, ext_m=ext_m, int_m=int_m, ext_n=ext_n, int_n=int_n, win_n=win_n)
        P("Перемычки %d-го этажа: наружные %d шт. %.2f м (из них окон %d шт. %.2f м) × 0,040 = %.3f; "
          "внутренние %d шт. %.2f м × 0,005 = %.3f; итого %.3f м³"
          % (lvl, ext_n, ext_m, win_n, win_m, ext_m * 0.040, int_n, int_m, int_m * 0.005, v))
    P("")

    # ── 6. Площади отделки ─────────────────────────────────────────────────
    perim = 2 * (m.W + m.D)
    gross_ext = perim * (m.H1 + m.H2)          # 55,2 × 5,40 = 298,1 м²
    win_area = sum(wd * 1.2 for _l, _o, _w, _s, wd, _lb in m.WINDOWS)
    ext_doors = [(wd, k) for _l, k, _o, _w, _s, wd, _lb in m.DOORS
                 if is_perim(_o, round(_w, 3))]
    ext_door_area = sum(wd * 2.0 for wd, _k in ext_doors)
    net_ext = gross_ext - win_area - ext_door_area
    P("Наружные стены: брутто %.2f м² (55,2 × 5,40); − окна %.1f − наружные двери %.1f (%.0f шт.) = %.2f м²"
      % (gross_ext, win_area, ext_door_area, len(ext_doors), net_ext))
    part_gross = part_net = 0.0
    for lvl in (1, 2):
        g = 2 * data[lvl]["after"] * H[lvl]
        holes = 2 * sum(wd * H[lvl] for wd, _k in part_openings(lvl))
        part_gross += g
        part_net += g - holes
        P("Перегородки %d-го этажа: брутто %.1f м², проёмы %.1f м², чистая %.1f м²"
          % (lvl, g, holes, g - holes))
    P("Перегородки всего: брутто %.1f м², чистая %.1f м²" % (part_gross, part_net))
    finish = net_ext + part_net
    P("ОТДЕЛКА СТЕН (внутренняя) = %.2f (наружные) + %.2f (перегородки) = %.1f м²" % (net_ext, part_net, finish))
    leaf_w = sum(wd for _l, k, _o, _w, _s, wd, _lb in m.DOORS if k != "open")
    arch_w = sum(wd for _l, k, _o, _w, _s, wd, _lb in m.DOORS if k == "open")
    n_leaf = len([1 for _l, k, _o, _w, _s, _wd, _lb in m.DOORS if k != "open"])
    n_arch = len([1 for _l, k, _o, _w, _s, _wd, _lb in m.DOORS if k == "open"])
    P("Двери: %d полотен, сумма ширин %.2f м → %.1f м² (h = 2,0); арки %d шт. %.2f м → %.1f м²"
      % (n_leaf, leaf_w, leaf_w * 2.0, n_arch, arch_w, arch_w * 2.0))
    P("Проёмы всего %d (двери %d + арки %d), окон %d, остекление %.1f м²"
      % (len(m.DOORS), n_leaf, n_arch, len(m.WINDOWS), win_area))
    P("")

    # ── 7. Ведомость: позиции 1–26 ─────────────────────────────────────────
    P = out.append
    d1, d2 = data[1], data[2]
    pos = [
        (1, "Стойки наружных стен 1-го этажа", "200×200×2800", "шт", d1["v_ext_st"], 1, "200x200"),
        (2, "Стойки перегородок 1-го этажа", "100×50×2800", "шт", d1["v_st"], 1, "100x50"),
        (3, "Обвязка нижняя и верхняя 1-го этажа (наружная)", "200×200", "м", 4.352, 1, "200x200"),
        (4, "Обвязка перегородок 1-го этажа", "100×50", "м", d1["v_ob"], 1, "100x50"),
        (5, "Перемычки проёмов 1-го этажа", "200×200 и 100×50", "м", d1["v_lint"], 1, "mix"),
        (6, "Лаги пола 1-го этажа", "200×200×16800", "шт", 12.096, 1, "200x200"),
        (7, "Доска пола 1-го этажа", "40×150", "м²", 7.982, 1, "40x150"),
        (8, "Балки перекрытия 1-го этажа", "200×200×5200", "шт", 6.032, 1, "200x200"),
        (9, "Подшивной потолок перекрытия 1-го этажа", "25×100", "м²", 4.692, 1, "25x100"),
        (10, "Стойки наружных стен 2-го этажа", "200×200×2700", "шт", d2["v_ext_st"], 1, "200x200"),
        (11, "Обвязка верхняя 2-го этажа и мауэрлат", "200×200", "м", 2.176, 1, "200x200"),
        (12, "Стропильные ноги", "150×250×6290", "шт", 10.380, 1, "150x250"),
        (13, "Коньковый брус", "150×200×16800", "м", 0.504, 1, "150x250"),
        (14, "Раскосы и подкосы стропильной системы", "100×100", "комплект", 0.500, 1, "строг"),
        (15, "Обрешётка кровли", "50×50×6290", "м", 0.629, 1, "25x100"),
        (16, "Брусок вентзазора", "50×50", "м", 1.251, 1, "25x100"),
        (17, "Подшивка свесов", "25×120", "м²", 0.420, 1, "25x100"),
        (18, "Балки перекрытия 2-го этажа", "200×200×5200", "шт", 6.032, 1, "200x200"),
        (19, "Подшивной потолок 2-го этажа", "25×100", "м²", 4.692, 1, "25x100"),
        (20, "Стойки перегородок 2-го этажа", "100×50×2600", "шт", d2["v_st"], 2, "100x50"),
        (21, "Обвязка перегородок 2-го этажа", "100×50", "м", d2["v_ob"], 2, "100x50"),
        (22, "Перемычки проёмов 2-го этажа", "200×200 и 100×50", "м", d2["v_lint"], 2, "mix"),
        (23, "Доска пола 2-го этажа", "40×150", "м²", 7.982, 2, "40x150"),
        (24, "Навес-терраса 4,5 × 3,0 м", "комплект", "комплект", 2.000, 3, "строг"),
        (25, "Хозблок 6,0 × 9,0 м", "комплект", "комплект", 9.320, 3, "строг"),
        (26, "Ограждение участка столбы и прожилины", "150×150 и 100×150", "комплект", 4.200, 3, "строг"),
    ]

    def rnd(x):
        # округление половины вверх
        return int(x + 0.5) if x >= 0 else -int(-x + 0.5)

    def market(v, key):
        if key == "mix":
            return None
        lo, hi = PRICE[key]
        return rnd(v * lo), rnd(v * hi)

    P("ПОЗИЦИИ ВЕДОМОСТИ")
    P("№ | объём, м³ | очередь | рынок, тыс ₽")
    q_sum = {1: 0.0, 2: 0.0, 3: 0.0}
    mkt = {1: [0, 0], 2: [0, 0], 3: [0, 0]}
    total = 0.0
    for n, name, size, unit, v, q, key in pos:
        v = round(v, 3)
        total = round(total + v, 3)
        q_sum[q] = round(q_sum[q] + v, 3)
        if key == "mix":
            lvl = 1 if n == 5 else 2
            ext_v = data[lvl]["ext_m"] * 0.040
            int_v = data[lvl]["int_m"] * 0.005
            lo = rnd(ext_v * 20 + int_v * 16)
            hi = rnd(ext_v * 28 + int_v * 24)
        else:
            lo, hi = market(v, key)
        mkt[q][0] += lo
        mkt[q][1] += hi
        P("%2d | %8.3f | %d | %d–%d" % (n, v, q, lo, hi))
    P("")
    P("ИТОГО 1–26: %.3f м³" % total)
    for q in (1, 2, 3):
        P("  Очередь %d: %.3f м³, рынок %d–%d тыс ₽" % (q, q_sum[q], mkt[q][0], mkt[q][1]))
    tot_min = sum(mkt[q][0] for q in (1, 2, 3))
    tot_max = sum(mkt[q][1] for q in (1, 2, 3))
    P("  рынок всего: %d–%d тыс ₽" % (tot_min, tot_max))
    reserve = round(total * 0.12 + 0.0005, 3)
    P("Запас 12%%: %.3f м³" % reserve)
    P("Заготовка (1–26 + опалубка 3,750 + запас): %.3f м³" % (total + 3.750 + reserve))
    P("")
    P("СВОДКА ДЛЯ ДОКУМЕНТОВ")
    P("  ИТОГО по позициям 1–26: %.3f м³ | О1 %.3f · О2 %.3f · О3 %.3f | рынок %d–%d тыс ₽"
      % (total, q_sum[1], q_sum[2], q_sum[3], tot_min, tot_max))
    P("  Заготовка: %d–%d самосвалов по 10 м³" % (13, 14))

    print("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())
