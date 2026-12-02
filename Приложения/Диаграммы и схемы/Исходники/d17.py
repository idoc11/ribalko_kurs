from svgkit import SVG

SIZE = 13
ST = dict(fill="#f2f2f2", stroke="#777", sw=1.3)


def box(s, x, y, text, w, h=44, bold=True, dash=False):
    return s.shape("process", x, y, text, w=w, h=h, size=SIZE, bold=bold,
                   dash=dash, **ST)


def build(path):
    s = SVG(900, 470, SIZE)
    s.body.append('<rect x="1" y="1" width="898" height="468" fill="#fff" stroke="#555" stroke-width="2"/>')
    s.text(16, 24, "Переходы между экранами", 13, anchor="start", bold=True)

    y1 = 92
    vh = box(s, 90, y1, "Вход", 130)
    cf = box(s, 330, y1, "Конфигурации", 160)
    cd = box(s, 565, y1, "Карточка", 140)
    fm = box(s, 800, y1, "Форма", 130)
    for a, b, t in [(vh, cf, "«Войти»"), (cf, cd, "название"), (cd, fm, "«Изменить»")]:
        s.line([a.right, b.left], head="arrow")
        s.label((a.right[0] + b.left[0]) / 2, y1 - 13, t, size=11)
    ya = 50
    s.line([cf.at(0.55, -1), (cf.at(0.55, -1)[0], ya), (fm.x, ya), fm.top], head="arrow")
    s.label((cf.x + fm.x) / 2 + 60, ya, "«+ Добавить»", size=11)

    # меню в шапке
    yb = 180
    s.shape("rbox", 525, yb, "Меню в шапке — на всех экранах после входа", w=730, h=34,
            size=12, bold=False, fill="#e9eef2", stroke="#555", sw=1.3)
    s.line([(cf.x, yb - 17), cf.bottom], head="arrow")
    s.line([(160, yb), (vh.x, yb), vh.bottom], head="arrow")
    s.label(vh.x + 6, (yb + vh.bottom[1]) / 2 + 4, "«Выход»", size=11, anchor="start")

    y3 = 272
    xs = [(395, "Сравнение\nи выбор", 150), (592, "Журнал", 110), (708, "Критерии", 100),
          (829, "Структура БД", 126)]
    row = [box(s, x, y3, t, w, h=48) for x, t, w in xs]
    for b in row:
        s.line([(b.x, yb + 17), b.top], head="arrow")
    s.line([row[0].right, row[1].left], head="arrow")
    s.label((row[0].right[0] + row[1].left[0]) / 2, y3 - 12, "сохранить", size=11)
    # отчёт — из журнала
    y4 = 362
    rp = box(s, row[1].x, y4, "Отчёт", 110)
    s.line([row[1].bottom, rp.top], head="arrow")
    s.label(row[1].x + 6, (row[1].bottom[1] + rp.top[1]) / 2, "«Отчёт»", size=11, anchor="start")
    # пользователи — только администратору
    us = box(s, 225, y3, "Пользователи", 130, h=48, dash=True)
    s.line([(us.x, yb + 17), us.top], head="arrow", dash=True)
    s.text(us.x, y3 + 42, "только администратору", 11)

    # оформление
    s.text(16, 410, "Оформление", 12, anchor="start", bold=True)
    sw_ = [("#0F5C73", "шапка и кнопки #0F5C73"), ("#1E8A4C", "отметка «в сравнении» #1E8A4C"),
           ("#F1F4F7", "фон #F1F4F7")]
    x = 16
    for col, t in sw_:
        s.body.append(f'<rect x="{x}" y="420" width="34" height="18" fill="{col}" stroke="#999"/>')
        s.text(x + 42, 429, t, 12, anchor="start")
        from svgkit import tw
        x += 42 + tw(t, 12) + 34
    s.text(16, 456, "Шрифт интерфейса: Segoe UI / Arial, 14 px; заголовки 21 px полужирные; "
           "сообщения об ошибках — на розовом фоне", 12, anchor="start")
    return s.save(path)
