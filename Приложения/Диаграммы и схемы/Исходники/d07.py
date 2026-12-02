from svgkit import SVG

SIZE = 13
MW = 236            # ширина блоков основной ветви
C = 30 + MW / 2     # ось основной ветви
SX = C + MW / 2 + 28 + 66   # ось боковой ветви
SW = 132            # ширина блоков боковой ветви
GAP = 13


def build(path):
    XR = SX + SW / 2 + 22    # ось обходной линии ветви ошибки
    s = SVG(int(XR + 12), 10, SIZE)
    y = 14
    nodes = []

    def put(kind, text, w=MW, h=None):
        nonlocal y
        hh = h or (34 if "\n" not in text else 50)
        n = s.shape(kind, C, y + hh / 2, text, w=w, h=hh)
        nodes.append(n)
        y += hh + GAP
        return n

    b = put("term", "Начало", w=120, h=30)
    i = put("data", "Ввод из БД: серверы, веса\nкритериев, требования")
    c1 = put("decision", "Серверы выбраны\nи Σw > 0?", w=200, h=62)
    p0 = put("process", "Нормирование весов wᵢ / Σw")
    l1 = put("loop_start", "Для каждого сервера")
    p1 = put("process", "Расчёт P, V, R, S, TCO по (4)–(8)")
    c2 = put("decision", "Требования\nвыполнены?", w=180, h=62)
    p3 = put("process", "Добавить в рейтинг")
    y += 4                                   # место для слияния ветвей
    e1 = put("loop_end", "Конец цикла по серверам")
    l2 = put("loop_start", "Для каждого критерия")
    p4 = put("process", "Нормировать по (10) или (11)")
    e2 = put("loop_end", "Конец цикла по критериям")
    p5 = put("process", "F = 100 · Σ wᵢ · nᵢ  (12)")
    p6 = put("process", "Сортировка по убыванию F")
    o = put("data", "Вывод рейтинга\nи оптимального варианта")
    en = put("term", "Конец", w=120, h=30)

    # основная ветвь — вертикальные линии со стрелками
    chain = [b, i, c1, p0, l1, p1, c2, p3, e1, l2, p4, e2, p5, p6, o, en]
    for a, z in zip(chain, chain[1:]):
        s.line([a.bottom, z.top], head=None)   # сверху вниз — без стрелок
    s.label(C + 6, c1.bottom[1] + GAP / 2 + 1, "да", anchor="start")
    s.label(C + 6, c2.bottom[1] + GAP / 2 + 1, "да", anchor="start")

    # ошибка ввода: вправо, затем вниз к «Конец»
    err = s.shape("data", SX, c1.y, "Сообщение\nоб ошибке", w=SW + 10, h=50)
    s.line([c1.right, err.left], head="arrow")
    s.label((c1.right[0] + err.left[0]) / 2 + 4, c1.y - 10, "нет")
    s.line([err.right, (XR, c1.y), (XR, en.y), en.right], head="arrow")

    # требования не выполнены: вправо, затем вниз и слияние с основной
    exc = s.shape("process", SX, c2.y, "В список\nисключённых", w=SW, h=50)
    s.line([c2.right, exc.left], head="arrow")
    s.label((c2.right[0] + exc.left[0]) / 2, c2.y - 10, "нет")
    ym = p3.bottom[1] + (e1.top[1] - p3.bottom[1]) / 2
    s.line([exc.bottom, (SX, ym), (C, ym)], head="arrow")

    s.h = int(y - GAP + 14)
    return s.save(path)
