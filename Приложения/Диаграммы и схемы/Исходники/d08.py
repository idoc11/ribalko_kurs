from svgkit import SVG

SIZE = 14


def cluster(s, x0, y0, x1, y1, title):
    s.body.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" '
                  'fill="none" stroke="#000" stroke-width="1.4" stroke-dasharray="8,5"/>')
    s.text(x0 + 12, y0 + 18, title, 14, anchor="start", bold=True)


def build(path):
    s = SVG(10, 10, SIZE)
    top, rowh, gap = 50, 56, 16
    rows = [top + 14 + rowh / 2 + i * (rowh + gap) for i in range(3)]

    # сервер приложения
    ax = 510
    app = s.shape("rbox", ax, rows[1], "app.py\nмаршруты, проверка ввода,\nразграничение прав, CSRF", w=240, h=72)
    mx = 830
    tpl = s.shape("rbox", mx, rows[0], "templates/*.html\nшаблоны Jinja2", w=230, h=rowh)
    calc = s.shape("rbox", mx, rows[1], "calc.py\nформулы (4)–(12), Фишберн", w=230, h=rowh)
    dbm = s.shape("rbox", mx, rows[2], "db.py\nсоздание и заполнение БД", w=230, h=rowh)
    bus = (app.right[0] + tpl.left[0]) / 2
    s.line([app.right, (bus, app.y)], head=None)
    for m in (tpl, calc, dbm):
        s.line([(bus, app.y), (bus, m.y), m.left], head="arrow")
    cl_y1 = rows[2] + rowh / 2 + 16
    cluster(s, app.left[0] - 26, top - 24, tpl.right[0] + 22, cl_y1,
            "Сервер приложения (Python 3, Flask)")

    # клиент
    bx = 120
    br = s.shape("rbox", bx, rows[1], "Веб-браузер\n(HTML, CSS, SVG)", w=170, h=56)
    cluster(s, br.left[0] - 20, rows[1] - 62, br.right[0] + 20, rows[1] + 50, "Клиент")
    s.line([(br.right[0], br.y - 12), (app.left[0], br.y - 12)], head="arrow")
    s.line([(app.left[0], br.y + 12), (br.right[0], br.y + 12)], head="arrow")
    lx = (br.right[0] + app.left[0]) / 2
    s.label(lx, br.y - 26, "HTTP-запрос", size=12)
    s.label(lx, br.y + 26, "HTML-страница", size=12)

    # база данных
    fx = tpl.right[0] + 22 + 40 + 85
    dbf = s.shape("cylinder", fx, rows[2], "server_select.db\nSQLite 3", w=170, h=70)
    s.line([dbm.right, (dbf.left[0], dbm.y)], head="arrow")
    ys = cl_y1 + 26
    s.line([app.bottom, (app.x, ys), (fx, ys), (fx, rows[2] + 35)], head="arrow")
    s.label((app.x + fx) / 2, ys, "SQL-запросы (параметризованные)", size=12)

    s.w = int(fx + 85 + 16)
    s.h = int(ys + 16)
    return s.save(path)
