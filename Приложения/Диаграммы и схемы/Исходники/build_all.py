"""Сборка схем: SVG → PNG, дополнение полями до пропорций рисунка в записке.

Запуск из этой папки: python build_all.py
Нужны: Python 3 (Pillow, matplotlib), Node.js с пакетом playwright.
Результат — PNG и SVG в папке «Диаграммы и схемы» (на уровень выше).
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgkit import fit_ratio, render  # noqa: E402

OUT = os.path.dirname(HERE)
# имя файла, модуль, соотношение сторон рамки рисунка в записке (ширина / высота)
ITEMS = [
    ("01_current_process", "d01", 3057525 / 2809875),
    ("02_use_case", "d02", 5943600 / 4276725),
    ("03_class", "d03", 6791325 / 3781425),
    ("06_er", "d06", 5943600 / 6162675),
    ("07_algorithm", "d07", 2524125 / 4495800),
    ("08_architecture", "d08", 5400675 / 1800225),
    ("09_infrastructure", "d09", 4676775 / 2266950),
    ("17_nav_map", "d17", 5943600 / 3105150),
]


def main(only=None):
    import importlib
    tmp = tempfile.mkdtemp()
    svgs = []
    for name, mod, _ in ITEMS:
        if only and name not in only:
            continue
        m = importlib.import_module(mod)
        svgs.append((name, m.build(os.path.join(tmp, name + ".svg"))))
    pngs = render([p for _, p in svgs], scale=4)
    ratios = {n: r for n, _, r in ITEMS}
    for (name, svg), png in zip(svgs, pngs):
        fit_ratio(png, ratios[name])
        shutil.copy(svg, os.path.join(OUT, name + ".svg"))
        shutil.copy(png, os.path.join(OUT, name + ".png"))
        print("готово:", name)
    if not only or "11_sensitivity" in only:
        import d11
        db = os.path.join(tmp, "calc.db")
        d11.build(os.path.join(OUT, "11_sensitivity.png"), db)
        print("готово: 11_sensitivity")
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main(sys.argv[1:] or None)
