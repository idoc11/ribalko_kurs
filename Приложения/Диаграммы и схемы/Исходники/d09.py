from svgkit import SVG
from d08 import cluster

SIZE = 14


def build(path):
    s = SVG(10, 10, SIZE)
    r0, r1, r2 = 98, 218, 346
    sx = 222
    ups = s.shape("rbox", sx, r0, "ИБП 1500 ВА\n(линейно-интерактивный)", w=230, h=54)
    srv = s.shape("rbox", sx, r1,
                  "Сервер БИС Dell PowerEdge T360\nXeon E-2488, 64 ГБ ECC\n"
                  "SSD 2×0,96 ТБ RAID 1 — ОС, ВМ, БД\nHDD 4×4 ТБ RAID 10 — документы, копии",
                  w=330, h=96, sw=2.4)
    swx = 535
    sw = s.shape("rbox", swx, r1, "Коммутатор\n1 Гбит/с", w=150, h=54)
    fw = s.shape("rbox", 782, r1, "Межсетевой экран\nи VPN-шлюз", w=190, h=54)
    nas = s.shape("rbox", 455, r2, "Сетевое хранилище\nрезервных копий", w=200, h=54)
    arm = s.shape("rbox", 697, r2, "АРМ сотрудников ЦРБ\n(до 15)", w=200, h=54)

    s.line([ups.bottom, srv.top], head="arrow")
    s.label(sx + 8, (ups.bottom[1] + srv.top[1]) / 2, "питание", anchor="start", size=12)
    s.line([srv.right, sw.left], head=None)
    s.line([sw.right, fw.left], head=None)
    yb = (sw.bottom[1] + nas.top[1]) / 2
    s.line([sw.bottom, (swx, yb), (nas.x, yb), nas.top], head="arrow")
    s.line([(swx, yb), (arm.x, yb), arm.top], head="arrow")
    s.label(nas.x - 8, (yb + nas.top[1]) / 2 + 1, "ежедневная копия", anchor="end", size=12)

    cluster(s, 22, 26, fw.right[0] + 24, r2 + 50, "Центральная районная библиотека")

    ox = fw.right[0] + 24 + 75 + 120
    br = s.shape("rbox", ox, r1 - 62, "6 филиалов\nАРМ сотрудников (до 20)", w=240, h=54)
    net = s.shape("ellipse", ox, r1 + 62, "Интернет: читатели,\nэлектронный каталог", w=240, h=64)
    bus = fw.right[0] + 24 + 34
    s.line([fw.right, (bus, fw.y)], head=None)
    s.line([(bus, fw.y), (bus, br.y), br.left], head="arrow")
    s.line([(bus, fw.y), (bus, net.y), net.left], head="arrow")
    s.label((bus + br.left[0]) / 2 + 2, br.y - 12, "VPN", size=12)

    s.w = int(ox + 120 + 16)
    s.h = int(r2 + 50 + 16)
    return s.save(path)
