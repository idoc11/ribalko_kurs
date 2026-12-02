from svgkit import SVG

SIZE = 14


def build(path):
    s = SVG(10, 10, SIZE)
    bx0 = 200
    lx, rx = bx0 + 165, bx0 + 495
    top, step = 96, 60
    row = lambda i: top + i * step + (24 if i >= 7 else 0)   # отступ блока администратора
    eng_cases = ["Войти в систему", "Просмотреть\nконфигурации", "Добавить / изменить\nконфигурацию",
                 "Выполнить сравнение\nи выбор", "Сохранить расчёт\nв журнал",
                 "Сформировать отчёт\nи CSV", "Просмотреть\nструктуру БД"]
    adm_cases = ["Настроить критерии\nи требования", "Удалить\nконфигурацию", "Управлять\nпользователями"]
    E = [s.shape("ellipse", lx, row(i), t, w=250, h=52) for i, t in enumerate(eng_cases)]
    A = [s.shape("ellipse", lx, row(7 + i), t, w=250, h=52) for i, t in enumerate(adm_cases)]
    find = s.shape("ellipse", rx, row(1), "Найти\nконфигурацию", w=230, h=52)
    check = s.shape("ellipse", rx, row(2), "Проверить\nвведённые данные", w=230, h=52)
    weights = s.shape("ellipse", rx, row(3), "Изменить веса\nдля расчёта", w=230, h=52)

    bx1 = rx + 115 + 30
    by1 = row(9) + 26 + 22
    s.body.insert(0, f'<rect x="{bx0}" y="20" width="{bx1 - bx0}" height="{by1 - 20}" '
                     'fill="none" stroke="#000" stroke-width="1.6"/>')
    s.text((bx0 + bx1) / 2, 46, "ИС «Выбор конфигурации сервера для БИС»", 15, bold=True)

    def dep(a, b, kind):
        s.line([a, b], head="open", dash=True, sw=1.3)
        s.label((a[0] + b[0]) / 2, a[1] - 12, f"«{kind}»", size=12)
    dep(find.left, E[1].right, "extend")
    dep(E[2].right, check.left, "include")
    dep(weights.left, E[3].right, "extend")

    # актёры слева
    ax = 92
    eng = s.actor(ax, row(3) - 45, "Инженер\n(специалист ИТ)")
    adm = s.actor(ax, row(8) - 34, "Администратор")
    hand_e = (ax + 26, row(3) - 45 + 23)
    hand_a = (ax + 26, row(8) - 34 + 23)
    for e in E:
        s.line([hand_e, e.left], head=None, sw=1.2)
    for a in A:
        s.line([hand_a, a.left], head=None, sw=1.2)
    # обобщение: администратор → инженер (полый треугольник у инженера)
    s.line([(ax, row(8) - 34 - 12), (ax, eng.y + eng.h / 2 + 4)], head="hollow", sw=1.4)

    s.w = int(bx1 + 16)
    s.h = int(by1 + 16)
    return s.save(path)
