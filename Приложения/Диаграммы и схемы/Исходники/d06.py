import os
import sqlite3
import tempfile

from svgkit import SVG, tw

SIZE = 13
RH = 22
SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Программа ServerSelect", "schema.sql")


def load_schema():
    """Поля, типы и ключи — из настоящей схемы БД программы."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    conn = sqlite3.connect(path)
    conn.executescript(open(SCHEMA, encoding="utf-8").read())
    out = {}
    for t in ["users", "servers", "criteria", "requirements", "calculations", "calc_items"]:
        fks = {r[3]: (r[2], r[4]) for r in conn.execute(f"PRAGMA foreign_key_list({t})")}
        out[t] = [(c[1], c[2], c[5], fks.get(c[1])) for c in conn.execute(f"PRAGMA table_info({t})")]
    conn.close()
    os.remove(path)
    return out


class Table:
    def __init__(self, s, x, y, name, cols):
        self.x, self.y, self.name, self.cols = x, y, name, cols
        k = 34
        n = max(tw(c[0], SIZE) for c in cols) + 16
        t = max(tw(c[1], SIZE) for c in cols) + 16
        self.w = k + n + t
        self.h = 24 + RH * len(cols)
        s.body.append(f'<rect x="{x}" y="{y}" width="{self.w:.1f}" height="24" fill="#e8eff3" stroke="#000" stroke-width="1.3"/>')
        s.text(x + self.w / 2, y + 12, name, SIZE, bold=True)
        for i, (cn, ct, pk, fk) in enumerate(cols):
            yy = y + 24 + i * RH
            s.body.append(f'<rect x="{x}" y="{yy}" width="{self.w:.1f}" height="{RH}" fill="#fff" stroke="#000" stroke-width="1"/>')
            s.body.append(f'<line x1="{x + k}" y1="{yy}" x2="{x + k}" y2="{yy + RH}" stroke="#000" stroke-width="1"/>')
            s.body.append(f'<line x1="{x + k + n:.1f}" y1="{yy}" x2="{x + k + n:.1f}" y2="{yy + RH}" stroke="#000" stroke-width="1"/>')
            key = "ПК" if pk else ("ВК" if fk else "")
            s.text(x + k / 2, yy + RH / 2, key, 12)
            if pk:
                s.body.append(f'<line x1="{x + k + 6}" y1="{yy + RH / 2 + 7}" x2="{x + k + 6 + tw(cn, SIZE):.1f}" '
                              f'y2="{yy + RH / 2 + 7}" stroke="#000" stroke-width="1"/>')
            s.text(x + k + 6, yy + RH / 2, cn, SIZE, anchor="start")
            s.text(x + k + n + 6, yy + RH / 2, ct, SIZE, anchor="start")
        s.body.append(f'<rect x="{x}" y="{y}" width="{self.w:.1f}" height="{self.h}" fill="none" stroke="#000" stroke-width="1.5"/>')

    def row_y(self, col):
        i = [c[0] for c in self.cols].index(col)
        return self.y + 24 + i * RH + RH / 2

    @property
    def left(self):
        return self.x

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h


def end_marks(s, x, y, one, side):
    """Подпись кратности у конца связи: side = +1 справа от x, -1 слева."""
    s.label(x + side * 9, y - 10, "1" if one else "∞", size=13, pad=1)


def build(path):
    sc = load_schema()
    # строка user_id (вторая) в calculations — на одной высоте со строкой users.id
    users_id_y = 40 + 24 + RH / 2
    ui = [c[0] for c in sc["calculations"]].index("user_id")
    return _build2(path, sc, users_id_y - (24 + ui * RH + RH / 2))


def _build2(path, sc, calcs_y):
    s = SVG(10, 10, SIZE)
    gx = 110
    users = Table(s, 20, 40, "users", sc["users"])
    crit = Table(s, 20, users.bottom + 80, "criteria", sc["criteria"])
    reqs = Table(s, 20, crit.bottom + 50, "requirements", sc["requirements"])
    c1r = max(users.right, crit.right, reqs.right)
    servers = Table(s, c1r + gx, users.row_y("id") + 40, "servers", sc["servers"])
    x3 = servers.right + gx
    calcs = Table(s, x3, calcs_y, "calculations", sc["calculations"])
    items = Table(s, x3, calcs.bottom + 60, "calc_items", sc["calc_items"])

    # users.id 1 — ∞ calculations.user_id (прямая над servers)
    y = users.row_y("id")
    s.line([(users.right, y), (calcs.left, y)], head=None)
    end_marks(s, users.right, y, True, 1)
    end_marks(s, calcs.left, y, False, -1)
    # users.id 1 — ∞ servers.created_by
    xa = servers.left - 26
    yb = servers.row_y("created_by")
    s.line([(xa, y), (xa, yb), (servers.left, yb)], head=None)
    s.body.append(f'<circle cx="{xa}" cy="{y}" r="3" fill="#000"/>')
    end_marks(s, servers.left, yb, False, -1)
    # servers.id 1 — ∞ calculations.best_server_id и calc_items.server_id
    ys = servers.row_y("id")
    xb = servers.right + gx / 2
    y1 = calcs.row_y("best_server_id")
    y2 = items.row_y("server_id")
    s.line([(servers.right, ys), (xb, ys)], head=None)
    s.line([(xb, min(ys, y1)), (xb, max(ys, y2))], head=None)
    s.line([(xb, y1), (calcs.left, y1)], head=None)
    s.line([(xb, y2), (items.left, y2)], head=None)
    s.body.append(f'<circle cx="{xb}" cy="{y1}" r="3" fill="#000"/>')
    end_marks(s, servers.right, ys, True, 1)
    end_marks(s, calcs.left, y1, False, -1)
    end_marks(s, items.left, y2, False, -1)
    # calculations.id 1 — ∞ calc_items.calc_id (справа)
    xr = max(calcs.right, items.right) + 34
    yc, yi = calcs.row_y("id"), items.row_y("calc_id")
    s.line([(calcs.right, yc), (xr, yc), (xr, yi), (items.right, yi)], head=None)
    end_marks(s, calcs.right, yc, True, 1)
    end_marks(s, items.right, yi, False, 1)
    # criteria.field, requirements.field — по имени показателя (без ВК)
    xf = max(crit.right, reqs.right) + 28
    yf1, yf2 = crit.row_y("field"), reqs.row_y("field")
    ym = servers.y + 24 + RH * 9
    s.line([(crit.right, yf1), (xf, yf1), (xf, yf2), (reqs.right, yf2)], head=None, dash=True, sw=1.3)
    s.line([(xf, ym), (servers.left, ym)], head="open", dash=True, sw=1.3)
    s.line([(xf, min(ym, yf1)), (xf, yf1)], head=None, dash=True, sw=1.3)
    s.label((xf + xa) / 2 - 4, ym - 13, "по полю field", size=11)

    # обозначения
    rows = [("ПК, имя", "первичный ключ"), ("ВК", "внешний ключ"),
            ("1 — ∞", "связь «один-ко-многим»"), ("- - - →", "связь по имени показателя"),
            ("INTEGER", "целое число"), ("REAL", "вещественное число"),
            ("VARCHAR(n)", "строка длиной до n"), ("TEXT", "текст"), ("DATETIME", "дата и время")]
    c1 = max(tw(a, 12) for a, _ in rows) + 18
    c2 = max(tw(b, 12) for _, b in rows) + 16
    lx, ly = x3, items.bottom + 60
    W = c1 + c2
    s.body.append(f'<rect x="{lx}" y="{ly}" width="{W:.1f}" height="24" fill="#e8eff3" stroke="#000" stroke-width="1.2"/>')
    s.text(lx + W / 2, ly + 12, "Обозначения", SIZE, bold=True)
    for i, (a, b) in enumerate(rows):
        yy = ly + 24 + i * RH
        s.body.append(f'<rect x="{lx}" y="{yy}" width="{W:.1f}" height="{RH}" fill="#fff" stroke="#000" stroke-width="1"/>')
        s.body.append(f'<line x1="{lx + c1:.1f}" y1="{yy}" x2="{lx + c1:.1f}" y2="{yy + RH}" stroke="#000" stroke-width="1"/>')
        s.text(lx + c1 / 2, yy + RH / 2, a, 12)
        s.text(lx + c1 + 7, yy + RH / 2, b, 12, anchor="start")
    lh = 24 + RH * len(rows)

    s.w = int(xr + 24)
    s.h = int(max(servers.bottom, reqs.bottom, ly + lh) + 20)
    return s.save(path)
