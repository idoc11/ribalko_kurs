from svgkit import SVG

SIZE = 14
MW = 330
XL = 175                 # слева — место для возвратной линии и подписи
C = XL + MW / 2
GAP = 20


def build(path):
    s = SVG(10, 10, SIZE)
    y = 16

    def put(kind, text, w=MW, h=None, **st):
        nonlocal y
        hh = h or (36 if "\n" not in text else 54)
        n = s.shape(kind, C, y + hh / 2, text, w=w, h=hh, **st)
        y += hh + GAP
        return n

    b = put("term", "Начало", w=150, h=34, sw=2.2)
    a = put("rbox", "Заведующий сектором автоматизации\nполучает задачу заменить сервер БИС")
    r = put("rbox", "Запрос коммерческих предложений\nу 3–5 поставщиков (эл. почта)")
    c = put("rbox", "Ручной перенос характеристик\nв электронную таблицу")
    d = put("rbox", "Сравнение «на глаз»,\nбез единых критериев и весов", dash=True)
    e = put("rbox", "Служебная записка директору ЦБС")
    q = put("decision", "Решение\nсогласовано?", w=210, h=78)
    f = put("rbox", "Подготовка обоснования\nначальной цены закупки")
    z = put("term", "Конец", w=150, h=34, sw=2.2)

    for u, v in zip([b, a, r, c, d, e, q, f], [a, r, c, d, e, q, f, z]):
        s.line([u.bottom, v.top], head="arrow")
    s.label(C + 8, q.bottom[1] + GAP / 2, "да", anchor="start")

    # возврат: «нет» — влево и вверх к ручному переносу
    xb = XL - 34
    s.line([q.left, (xb, q.y), (xb, c.y), c.left], head="arrow")
    s.label(xb - 8, (q.y + c.y) / 2, "уточнить\nхарактеристики", size=12, anchor="end")
    s.label((q.left[0] + xb) / 2 + 6, q.y - 11, "нет", size=12)

    # примечание о проблемах — справа от сравнения
    nx = C + MW / 2 + 40 + 130
    note = s.shape("note", nx, d.y,
                   "Проблемы: потеря времени\nна перенос данных, ошибки\nввода, субъективность\nоценки, нет истории решений",
                   w=260, h=96, size=13)
    s.line([d.right, note.left], head=None, dot=True, sw=1.4)

    s.w = int(nx + 130 + 16)
    s.h = int(y - GAP + 16)
    return s.save(path)
