"""Мини-набор для построения схем в SVG с точной разметкой.

Все размеры — в условных единицах (px). Текст измеряется шрифтом
DejaVu Sans, поэтому подписи не выходят за границы блоков.
"""

import math
from html import escape

from PIL import ImageFont

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
_F = {
    False: ImageFont.truetype(FONT_DIR + "DejaVuSans.ttf", 200),
    True: ImageFont.truetype(FONT_DIR + "DejaVuSans-Bold.ttf", 200),
}


def tw(s, size, bold=False):
    """Ширина строки в px."""
    return _F[bold].getlength(s) * size / 200


def lines_w(text, size, bold=False):
    return max(tw(t, size, bold) for t in text.split("\n"))


class Node:
    def __init__(self, x, y, w, h, kind="box", sk=0):
        self.x, self.y, self.w, self.h, self.kind = x, y, w, h, kind
        self.sk = sk      # скос параллелограмма: боковые точки сдвинуты

    @property
    def top(self):
        return (self.x, self.y - self.h / 2)

    @property
    def bottom(self):
        return (self.x, self.y + self.h / 2)

    @property
    def left(self):
        return (self.x - self.w / 2 + self.sk / 2, self.y)

    @property
    def right(self):
        return (self.x + self.w / 2 - self.sk / 2, self.y)

    def at(self, fx, fy):
        """Точка на рамке: fx, fy от -1 до 1 относительно центра."""
        return (self.x + fx * self.w / 2, self.y + fy * self.h / 2)


class SVG:
    def __init__(self, w, h, size=14):
        self.w, self.h, self.size = w, h, size
        self.body = []
        self.top_layer = []

    # ---------- текст ----------
    def text(self, x, y, text, size=None, anchor="middle", bold=False,
             italic=False, fill="#000", lh=1.22, layer=None):
        size = size or self.size
        rows = text.split("\n")
        y0 = y - (len(rows) - 1) * size * lh / 2 + size * 0.36
        out = layer if layer is not None else self.body
        for i, r in enumerate(rows):
            out.append(
                f'<text x="{x:.1f}" y="{y0 + i * size * lh:.1f}" '
                f'font-size="{size}" text-anchor="{anchor}"'
                + (' font-weight="bold"' if bold else "")
                + (' font-style="italic"' if italic else "")
                + f' fill="{fill}">{escape(r)}</text>'
            )

    def label(self, x, y, text, size=None, anchor="middle", pad=3,
              bold=False):
        """Подпись на белой подложке (поверх линий)."""
        size = size or self.size - 2
        rows = text.split("\n")
        w = lines_w(text, size, bold) + 2 * pad
        h = len(rows) * size * 1.22 + 2 * pad - size * 0.22
        x0 = {"middle": x - w / 2, "start": x - pad, "end": x - w + pad}[anchor]
        self.top_layer.append(
            f'<rect x="{x0:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" '
            f'height="{h:.1f}" fill="#fff"/>'
        )
        self.text(x, y, text, size, anchor, bold, layer=self.top_layer)

    # ---------- фигуры ----------
    def _style(self, sw=1.5, dash=False, fill="#fff", stroke="#000"):
        d = ' stroke-dasharray="7,4"' if dash else ""
        return (f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}')

    def rect(self, x, y, w, h, rx=0, **st):
        self.body.append(
            f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" '
            f'width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            + self._style(**st) + "/>"
        )
        return Node(x, y, w, h)

    def polygon(self, pts, **st):
        p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        self.body.append(f'<polygon points="{p}" ' + self._style(**st) + "/>")

    def shape(self, kind, x, y, text, w=None, h=None, size=None, bold=False,
              pad=12, **st):
        size = size or self.size
        n = len(text.split("\n"))
        tw_ = lines_w(text, size, bold)
        if w is None:
            extra = {"data": 0.7, "decision": 1.0, "loop": 0.4}.get(kind, 0)
            w = tw_ * (1 + extra) + 2 * pad
        if h is None:
            h = n * size * 1.22 + 2 * (pad - 3)
            if kind == "decision":
                h = h * 1.9
        x0, x1, y0, y1 = x - w / 2, x + w / 2, y - h / 2, y + h / 2
        if kind == "process":
            self.rect(x, y, w, h, **st)
        elif kind == "rbox":
            self.rect(x, y, w, h, rx=10, **st)
        elif kind == "term":
            self.rect(x, y, w, h, rx=h / 2, **st)
        elif kind == "data":
            s = h * 0.4
            self.polygon([(x0 + s, y0), (x1, y0), (x1 - s, y1), (x0, y1)], **st)
        elif kind == "decision":
            self.polygon([(x, y0), (x1, y), (x, y1), (x0, y)], **st)
        elif kind == "loop_start":
            c = h * 0.32
            self.polygon([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1),
                          (x0, y1), (x0, y0 + c)], **st)
        elif kind == "loop_end":
            c = h * 0.32
            self.polygon([(x0, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1),
                          (x0 + c, y1), (x0, y1 - c)], **st)
        elif kind == "ellipse":
            self.body.append(
                f'<ellipse cx="{x}" cy="{y}" rx="{w / 2:.1f}" ry="{h / 2:.1f}" '
                + self._style(**st) + "/>")
        elif kind == "note":
            f = 12
            self.polygon([(x0, y0), (x1 - f, y0), (x1, y0 + f), (x1, y1),
                          (x0, y1)], **st)
            self.body.append(
                f'<polyline points="{x1 - f},{y0} {x1 - f},{y0 + f} {x1},{y0 + f}" '
                'fill="none" stroke="#000" stroke-width="1"/>')
        elif kind == "cylinder":
            e = 9
            self.body.append(
                f'<path d="M{x0},{y0 + e} A{w / 2},{e} 0 0 1 {x1},{y0 + e} '
                f'L{x1},{y1 - e} A{w / 2},{e} 0 0 1 {x0},{y1 - e} Z" '
                + self._style(**st) + "/>")
            self.body.append(
                f'<path d="M{x0},{y0 + e} A{w / 2},{e} 0 0 0 {x1},{y0 + e}" '
                'fill="none" stroke="#000" stroke-width="1.5"/>')
            y = y + e / 2
        if text:
            self.text(x, y, text, size, bold=bold)
        sk = h * 0.4 if kind == "data" else 0
        return Node(x, y if kind != "cylinder" else y - 4.5, w, h, kind, sk)

    def actor(self, x, y, name, size=None):
        """Человечек UML: (x, y) — центр головы. Возвращает узел-рамку."""
        size = size or self.size
        r = 11
        self.body.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" '
                         'stroke="#000" stroke-width="1.6"/>')
        seg = [((x, y + r), (x, y + r + 30)), ((x - 22, y + r + 12), (x + 22, y + r + 12)),
               ((x, y + r + 30), (x - 18, y + r + 56)), ((x, y + r + 30), (x + 18, y + r + 56))]
        for (a, b), (c, d) in seg:
            self.body.append(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" '
                             'stroke="#000" stroke-width="1.6"/>')
        self.text(x, y + r + 74, name, size)
        n = len(name.split("\n"))
        h = r + 56 + 10 + n * size * 1.22
        return Node(x, y - r + h / 2, max(44, lines_w(name, size)), h, "actor")

    # ---------- линии ----------
    def line(self, pts, head="arrow", tail=None, dash=False, dot=False,
             sw=1.4):
        d = (' stroke-dasharray="7,4"' if dash else
             ' stroke-dasharray="2,4"' if dot else "")
        p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        self.body.append(f'<polyline points="{p}" fill="none" stroke="#000" '
                         f'stroke-width="{sw}"{d} stroke-linejoin="round"/>')
        if head:
            self._head(pts[-2], pts[-1], head)
        if tail:
            self._head(pts[1], pts[0], tail)

    def _head(self, a, b, kind):
        ang = math.atan2(b[1] - a[1], b[0] - a[0])

        def rot(dx, dy):
            return (b[0] + dx * math.cos(ang) - dy * math.sin(ang),
                    b[1] + dx * math.sin(ang) + dy * math.cos(ang))
        if kind == "arrow":
            self.polygon([b, rot(-9, -3.6), rot(-9, 3.6)], fill="#000", sw=1)
        elif kind == "open":
            p1, p2 = rot(-12, -6), rot(-12, 6)
            self.body.append(f'<polyline points="{p1[0]:.1f},{p1[1]:.1f} {b[0]:.1f},{b[1]:.1f} '
                             f'{p2[0]:.1f},{p2[1]:.1f}" fill="none" stroke="#000" stroke-width="1.4"/>')
        elif kind == "hollow":
            self.polygon([b, rot(-17, -10), rot(-17, 10)], fill="#fff", sw=1.4)
        elif kind == "diamond":
            self.polygon([b, rot(-11, -6), rot(-22, 0), rot(-11, 6)], fill="#000", sw=1)

    def save(self, path):
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" '
               f'height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
               f'font-family="DejaVu Sans">'
               f'<rect width="100%" height="100%" fill="#fff"/>'
               + "".join(self.body) + "".join(self.top_layer) + "</svg>")
        open(path, "w", encoding="utf-8").write(svg)
        return path


def render(svg_paths, scale=3):
    """SVG → PNG через Chromium (Playwright для Node.js, файл render.js)."""
    import os, subprocess
    js = os.path.join(os.path.dirname(os.path.abspath(__file__)), "render.js")
    subprocess.run(["node", js, str(scale)] + list(svg_paths), check=True)
    return [p[:-4] + ".png" for p in svg_paths]


def fit_ratio(png, ratio, out=None):
    """Дополнить PNG белыми полями до соотношения сторон ratio = w/h."""
    from PIL import Image
    im = Image.open(png).convert("RGB")
    w, h = im.size
    if abs(w / h - ratio) < 1e-3:
        im.save(out or png)
        return
    if w / h > ratio:
        nh = round(w / ratio)
        canvas = Image.new("RGB", (w, nh), "white")
        canvas.paste(im, (0, (nh - h) // 2))
    else:
        nw = round(h * ratio)
        canvas = Image.new("RGB", (nw, h), "white")
        canvas.paste(im, ((nw - w) // 2, 0))
    canvas.save(out or png, optimize=True)
