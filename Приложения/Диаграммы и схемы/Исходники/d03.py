from svgkit import SVG, Node, tw
from html import escape

SIZE = 13
LH = 17


def class_box(s, x, y, name, attrs, methods, w=None):
    """Класс UML: (x, y) — левый верхний угол. Возвращает Node."""
    rows = attrs + methods
    w = w or max(tw(r, SIZE) for r in rows + [name]) + 20
    hh = 24
    ha = len(attrs) * LH + 10
    hm = len(methods) * LH + 10
    h = hh + ha + hm
    s.body.append(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" fill="#fff" stroke="#000" stroke-width="1.4"/>')
    s.body.append(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{hh}" fill="#e8eff3" stroke="#000" stroke-width="1.4"/>')
    s.text(x + w / 2, y + hh / 2, name, SIZE, bold=True)
    s.body.append(f'<line x1="{x}" y1="{y + hh + ha}" x2="{x + w:.1f}" y2="{y + hh + ha}" stroke="#000" stroke-width="1.2"/>')
    for i, a in enumerate(attrs):
        s.text(x + 8, y + hh + 5 + LH / 2 + i * LH, a, SIZE, anchor="start")
    for i, m in enumerate(methods):
        s.text(x + 8, y + hh + ha + 5 + LH / 2 + i * LH, m, SIZE, anchor="start")
    return Node(x + w / 2, y + h / 2, w, h)


def mult(s, x, y, text, anchor="start"):
    s.label(x, y, text, size=12, anchor=anchor, pad=2)


def build(path):
    s = SVG(10, 10, SIZE)
    # левая колонка
    x1 = 20
    user = class_box(s, x1, 20, "Пользователь",
                     ["- id: целое", "- login: строка", "- passwordHash: строка",
                      "- fullName: строка", "- role: строка"],
                     ["+ проверитьПароль(пароль: строка): логический",
                      "+ являетсяАдминистратором(): логический"])
    calc = class_box(s, x1 + 40, user.bottom[1] + 70, "Расчёт",
                     ["- id: целое", "- createdAt: дата и время", "- title: строка",
                      "- useFilter: логический", "- weightsJson: строка"],
                     ["+ сохранить(): целое", "+ выгрузитьCSV(): строка"])
    item = class_box(s, x1 + 40, calc.bottom[1] + 70, "СтрокаРасчёта",
                     ["- serverName: строка", "- score: вещественное", "- place: целое",
                      "- passed: логический", "- reasons: строка"],
                     ["+ получитьМесто(): целое"], w=calc.w)
    # центральная колонка
    x2 = user.right[0] + 120
    srv = class_box(s, x2, 60, "КонфигурацияСервера",
                    ["- id: целое", "- name: строка", "- cpuModel: строка", "- cores: целое",
                     "- threads: целое", "- freqGhz: вещественное", "- ramGb: целое",
                     "- ramMaxGb: целое", "- ssdCount, hddCount: целое",
                     "- ssdTb, hddTb: вещественное", "- ssdRaid, hddRaid: строка",
                     "- bays, netPorts: целое", "- psuRedundant, hotSwap,",
                     "\u00a0\u00a0bmc, ecc: логический", "- powerW: целое",
                     "- priceTrub: вещественное", "- inCompare: логический"],
                    ["+ рассчитатьПроизводительность(): вещественное",
                     "+ рассчитатьЁмкость(): вещественное",
                     "+ рассчитатьНадёжность(): целое",
                     "+ рассчитатьМасштабируемость(): вещественное",
                     "+ рассчитатьСтоимостьВладения(): вещественное"])
    # правая колонка
    x3 = srv.right[0] + 120
    ev = class_box(s, x3, 20, "Оценщик", ["- веса: словарь"],
                   ["+ рассчитатьВесаФишберна(ранги: список): список",
                    "+ оценить(серверы, критерии,", "\u00a0\u00a0\u00a0\u00a0требования): Результат"])
    crit = class_box(s, x3, ev.bottom[1] + 60, "Критерий",
                     ["- code: строка", "- name: строка", "- field: строка", "- direction: строка",
                      "- rank: целое", "- weight: вещественное", "- target: вещественное",
                      "- active: логический"],
                     ["+ нормировать(x: вещественное,", "\u00a0\u00a0\u00a0\u00a0лучшее: вещественное): вещественное"],
                     w=ev.w)
    req = class_box(s, x3, crit.bottom[1] + 60, "Требование",
                    ["- name: строка", "- field: строка", "- op: строка",
                     "- value: вещественное", "- active: логический"],
                    ["+ проверить(сервер: КонфигурацияСервера):", "\u00a0\u00a0\u00a0\u00a0логический"], w=ev.w)

    # ---- связи ----
    # Пользователь 1 — 0..* Расчёт «выполняет» (вертикаль слева)
    xa = calc.left[0] + 30
    s.line([(xa, user.bottom[1]), (xa, calc.top[1])], head=None)
    mult(s, xa + 5, user.bottom[1] + 11, "1")
    mult(s, xa + 5, calc.top[1] - 11, "0..*")
    s.label(xa + 8, (user.bottom[1] + calc.top[1]) / 2, "выполняет", anchor="start", size=12)
    # Расчёт 1 ◆— 1..* СтрокаРасчёта «содержит»
    xc = calc.x
    s.line([(xc, item.top[1]), (xc, calc.bottom[1])], head="diamond")
    mult(s, xc + 6, calc.bottom[1] + 20, "1")
    mult(s, xc + 6, item.top[1] - 11, "1..*")
    s.label(xc + 8, (calc.bottom[1] + item.top[1]) / 2 + 4, "содержит", anchor="start", size=12)
    # Пользователь 1 — 0..* Конфигурация «добавляет»
    ya = srv.top[1] + 30
    s.line([(user.right[0], ya), (srv.left[0], ya)], head=None)
    mult(s, user.right[0] + 5, ya - 11, "1")
    mult(s, srv.left[0] - 5, ya - 11, "0..*", anchor="end")
    s.label((user.right[0] + srv.left[0]) / 2, ya + 12, "добавляет", size=12)
    # Расчёт 0..* — 0..1 Конфигурация «оптимальный»
    yb = calc.y
    s.line([(calc.right[0], yb), (srv.left[0], yb)], head=None)
    mult(s, calc.right[0] + 5, yb - 11, "0..*")
    mult(s, srv.left[0] - 5, yb - 11, "0..1", anchor="end")
    s.label((calc.right[0] + srv.left[0]) / 2, yb + 12, "оптимальный", size=12)
    # СтрокаРасчёта 0..* — 0..1 Конфигурация «относится к» (с изломом)
    yc = srv.bottom[1] - 30
    xm = (item.right[0] + srv.left[0]) / 2
    s.line([(item.right[0], item.y), (xm, item.y), (xm, yc), (srv.left[0], yc)], head=None)
    mult(s, item.right[0] + 5, item.y - 11, "0..*")
    mult(s, srv.left[0] - 5, yc - 11, "0..1", anchor="end")
    s.label(xm + 8, (item.y + yc) / 2, "относится к", anchor="start", size=12)
    # Оценщик 1 → 1..* Конфигурация «оценивает»
    yd = ev.y
    s.line([(ev.left[0], yd), (srv.right[0], yd)], head="open")
    mult(s, ev.left[0] - 5, yd - 11, "1", anchor="end")
    mult(s, srv.right[0] + 5, yd - 11, "1..*")
    s.label((ev.left[0] + srv.right[0]) / 2, yd + 12, "оценивает", size=12)
    # Оценщик 1 → 1..* Критерий «использует»
    xe = ev.x
    s.line([(xe, ev.bottom[1]), (xe, crit.top[1])], head="open")
    mult(s, xe + 6, ev.bottom[1] + 11, "1")
    mult(s, xe + 6, crit.top[1] - 11, "1..*")
    s.label(xe - 8, (ev.bottom[1] + crit.top[1]) / 2, "использует", anchor="end", size=12)
    # Оценщик 1 → 0..* Требование «использует» (обход справа)
    xr = ev.right[0] + 26
    s.line([(ev.right[0], ev.y), (xr, ev.y), (xr, req.y), (req.right[0], req.y)], head="open")
    mult(s, ev.right[0] + 4, ev.y - 11, "1")
    mult(s, req.right[0] + 4, req.y - 11, "0..*")
    s.label(xr + 6, crit.y, "использует", anchor="start", size=12)

    # ---- обозначения (справа) ----
    lx0 = x3
    rows = [("блок класса", "имя / атрибуты / методы"), ("-", "private, закрытый"),
            ("+", "public, открытый"), ("линия", "ассоциация"),
            ("линия со стрелкой", "направленная ассоциация (использует)"),
            ("закрашенный ромб", "композиция «состоит из»"),
            ("1, 0..1, 0..*, 1..*", "кратность"),
            ("типы", "целое, вещественное, строка,\nлогический, дата и время")]
    c1 = max(tw(a, 12) for a, _ in rows) + 16
    c2 = max(max(tw(t, 12) for t in b.split("\n")) for _, b in rows) + 16
    ly = req.bottom[1] + 40
    W = c1 + c2
    s.body.append(f'<rect x="{lx0}" y="{ly}" width="{W:.1f}" height="24" fill="#e8eff3" stroke="#000" stroke-width="1.2"/>')
    s.text(lx0 + W / 2, ly + 12, "Обозначения", SIZE, bold=True)
    yy = ly + 24
    for a, b in rows:
        rh = 22 * len(b.split("\n"))
        s.body.append(f'<line x1="{lx0}" y1="{yy}" x2="{lx0 + W:.1f}" y2="{yy}" stroke="#000" stroke-width="1"/>')
        s.text(lx0 + c1 / 2, yy + rh / 2, a, 12)
        s.text(lx0 + c1 + 8, yy + rh / 2, b, 12, anchor="start", lh=1.3)
        yy += rh
    lh = yy - ly
    s.body.append(f'<rect x="{lx0}" y="{ly}" width="{W:.1f}" height="{lh}" fill="none" stroke="#000" stroke-width="1.2"/>')
    s.body.append(f'<line x1="{lx0 + c1:.1f}" y1="{ly + 24}" x2="{lx0 + c1:.1f}" y2="{ly + lh}" stroke="#000" stroke-width="1"/>')

    s.w = int(max(lx0 + c1 + c2, xr + 6 + tw('использует', 12)) + 20)
    s.h = int(max(item.bottom[1], srv.bottom[1], req.bottom[1], ly + lh) + 20)
    return s.save(path)
