"""Работа с БД SQLite: создание схемы и заполнение
начальными данными."""

import json
import os
import sqlite3

from werkzeug.security import generate_password_hash

from calc import derive, evaluate, fishburn

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get(
    "SERVER_DB", os.path.join(BASE_DIR, "server_select.db")
)
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")


def connect(path=None):
    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SERVER_FIELDS = [
    "name",
    "vendor",
    "form_factor",
    "cpu_model",
    "cores",
    "threads",
    "freq_ghz",
    "ram_gb",
    "ram_max_gb",
    "ssd_count",
    "ssd_tb",
    "ssd_raid",
    "hdd_count",
    "hdd_tb",
    "hdd_raid",
    "bays",
    "net_ports",
    "net_speed_gbps",
    "psu_redundant",
    "hot_swap",
    "bmc",
    "ecc",
    "warranty_years",
    "power_w",
    "price_trub",
    "pros",
    "cons",
    "in_compare",
]

# Процессоры и шасси — по спецификациям производителей;
# энергопотребление (типовая нагрузка) и стоимость —
# проектные допущения.
# fmt: off
SERVERS = [
    ('Dell PowerEdge T150', 'Dell', 'Tower', 'Intel Xeon E-2314',
     4, 4, 2.8, 16, 128, 0, 0, 'none', 2, 2.0, '1', 4, 2, 1, 0,
     0, 1, 1, 3, 90, 310,
     'Низкая цена, тихая работа, не требует серверной стойки',
     '4 потока, 16 ГБ ОЗУ, нет SSD, один блок питания', 1),
    ('HPE ProLiant ML30 Gen11', 'HPE', 'Tower',
     'Intel Xeon E-2434', 4, 8, 3.4, 32, 128, 2, 0.96, '1', 2,
     4.0, '1', 4, 4, 1, 0, 0, 1, 1, 3, 120, 540,
     'Сбалансированная цена, SSD под БД, 4 порта 1 Гбит/с',
     'Один блок питания, диски без горячей замены', 1),
    ('Dell PowerEdge T360', 'Dell', 'Tower', 'Intel Xeon E-2488',
     8, 16, 3.2, 64, 128, 2, 0.96, '1', 4, 4.0, '10', 8, 2, 1, 1,
     1, 1, 1, 3, 180, 960,
     'Резервирование БП, горячая замена дисков, 8 отсеков 3,5"',
     'Максимум 128 ГБ ОЗУ, только один процессор', 1),
    ('Lenovo ThinkSystem SR650 V3', 'Lenovo', 'Rack 2U',
     'Intel Xeon Silver 4410Y', 12, 24, 2.0, 128, 1024, 2, 0.96,
     '1', 6, 4.0, '6', 12, 4, 10, 1, 1, 1, 1, 3, 330, 1880,
     'Большой запас по ОЗУ и дискам, сеть 10 Гбит/с',
     'Высокая цена, нужна стойка и серверное помещение, шум', 1),
    ('Dell PowerEdge R360', 'Dell', 'Rack 1U',
     'Intel Xeon E-2456', 6, 12, 2.9, 32, 128, 2, 0.96, '1', 2,
     4.0, '1', 4, 2, 1, 1, 1, 1, 1, 3, 140, 820,
     'Компактный, резервирование БП',
     'Нужна стойка, мало отсеков', 0),
    ('HPE ProLiant DL20 Gen11', 'HPE', 'Rack 1U',
     'Intel Xeon E-2436', 6, 12, 2.9, 32, 128, 0, 0, 'none', 2,
     4.0, '1', 2, 2, 1, 1, 1, 1, 1, 3, 110, 690,
     'Низкое энергопотребление', 'Только 2 отсека, нет SSD', 0),
    ('Lenovo ThinkSystem ST50 V3', 'Lenovo', 'Tower',
     'Intel Xeon E-2414', 4, 4, 2.6, 16, 128, 0, 0, 'none', 2,
     2.0, '1', 4, 1, 1, 0, 0, 0, 1, 1, 85, 290,
     'Минимальная цена', 'Нет BMC, 1 порт, гарантия 1 год', 0),
    ('Lenovo ThinkSystem ST250 V3', 'Lenovo', 'Tower',
     'Intel Xeon E-2488', 8, 16, 3.2, 64, 128, 2, 0.96, '1', 4,
     4.0, '10', 8, 2, 1, 1, 1, 1, 1, 3, 175, 930,
     'Аналог Dell T360, XClarity Controller',
     'Максимум 128 ГБ ОЗУ', 0),
    ('HPE ProLiant ML110 Gen11', 'HPE', 'Tower',
     'Intel Xeon Bronze 3408U', 8, 8, 1.8, 32, 1024, 2, 0.96,
     '1', 4, 4.0, '5', 8, 2, 1, 1, 1, 1, 1, 3, 210, 1150,
     'Большой запас по ОЗУ',
     'Низкая частота, нет Hyper-Threading', 0),
    ('Dell PowerEdge T550', 'Dell', 'Tower',
     'Intel Xeon Silver 4310', 12, 24, 2.1, 64, 512, 2, 0.96,
     '1', 4, 4.0, '10', 8, 2, 1, 1, 1, 1, 1, 3, 260, 1450,
     'Двухпроцессорная платформа',
     'Дорого, предыдущее поколение', 0),
    ('Lenovo ThinkSystem SR250 V3', 'Lenovo', 'Rack 1U',
     'Intel Xeon E-2434', 4, 8, 3.4, 32, 128, 2, 0.48, '1', 2,
     4.0, '1', 4, 2, 1, 1, 1, 1, 1, 3, 115, 640,
     'Резервирование БП в 1U', 'Нужна стойка', 0),
    ('Отечественная 2U-платформа (типовая)',
     'Российский производитель', 'Rack 2U',
     'Intel Xeon Silver 4410Y', 12, 24, 2.0, 64, 1024, 2, 0.96,
     '1', 4, 4.0, '10', 12, 2, 10, 1, 1, 1, 1, 3, 300, 1350,
     'Наличие в реестре российской продукции (допущение)',
     'Нужна стойка', 0),
    ('Отечественный сервер Tower (типовой)',
     'Российский производитель', 'Tower', 'Intel Xeon E-2456', 6,
     12, 2.9, 32, 128, 2, 0.96, '1', 2, 4.0, '1', 4, 2, 1, 0, 0,
     1, 1, 3, 130, 620,
     'Наличие в реестре российской продукции (допущение)',
     'Один блок питания', 0),
    ('HPE ProLiant DL360 Gen11', 'HPE', 'Rack 1U',
     'Intel Xeon Silver 4410Y', 12, 24, 2.0, 64, 1024, 4, 0.96,
     '10', 0, 0, 'none', 8, 4, 1, 1, 1, 1, 1, 3, 280, 1650,
     'Высокая плотность', 'Только SFF-диски, мала ёмкость', 0),
    ('Dell PowerEdge R760', 'Dell', 'Rack 2U',
     'Intel Xeon Silver 4510', 12, 24, 2.4, 128, 1024, 2, 0.96,
     '1', 8, 4.0, '6', 12, 4, 10, 1, 1, 1, 1, 3, 380, 2400,
     'Максимальный запас ресурсов', 'Самый дорогой вариант', 0),
    ('Офисный компьютер в роли сервера', 'Сборка', 'Desktop',
     'Intel Core i5-12400', 6, 12, 2.5, 32, 128, 1, 1.0, 'none',
     1, 4.0, 'none', 2, 1, 1, 0, 0, 0, 0, 1, 75, 120,
     'Очень дешёвый', 'Нет ECC, нет RAID, нет BMC', 0),
]
# fmt: on

# fmt: off
# логин, пароль, ФИО и должность, роль
# (учётные записи вымышленные)
USERS = [
    ("admin", "Admin2026!", "Кудрин Михаил (администратор)",
     "admin"),
    ("engineer", "Engineer2026!",
     "Петрова Анна Сергеевна (инженер ЦБС)", "engineer"),
    ("engineer2", "Engineer2026!",
     "Соколов Илья Павлович (специалист ИТ)", "engineer"),
    ("admin2", "Admin2026!",
     "Морозова Елена Викторовна (зав. сектором автоматизации)",
     "admin"),
    ("kuznetsov", "Engineer2026!",
     "Кузнецов Дмитрий Олегович (инженер ЦРБ)", "engineer"),
    ("zaitseva", "Engineer2026!",
     "Зайцева Ирина Андреевна (методист по автоматизации)",
     "engineer"),
    ("belov", "Engineer2026!",
     "Белов Константин Романович (системный администратор)",
     "engineer"),
    ("gromova", "Engineer2026!",
     "Громова Светлана Евгеньевна (заместитель директора)",
     "engineer"),
    ("pavlov", "Engineer2026!",
     "Павлов Артём Игоревич (инженер-программист)", "engineer"),
    ("filial1", "Engineer2026!",
     "Смирнова Татьяна Ивановна (ИТ, филиал № 1)", "engineer"),
    ("filial2", "Engineer2026!",
     "Волков Андрей Сергеевич (ИТ, филиал № 2)", "engineer"),
    ("filial3", "Engineer2026!",
     "Никитина Мария Павловна (ИТ, филиал № 3)", "engineer"),
    ("filial4", "Engineer2026!",
     "Лебедев Сергей Алексеевич (ИТ, филиал № 4)", "engineer"),
    ("filial5", "Engineer2026!",
     "Фёдорова Наталья Юрьевна (ИТ, филиал № 5)", "engineer"),
    ("filial6", "Engineer2026!",
     "Орлов Павел Викторович (ИТ, филиал № 6)", "engineer"),
]

# код, название, показатель, единица, направление, ранг, порог,
# признак действия; первые 7 критериев действуют
CRITERIA = [
    ("K4", "Надёжность", "reliability", "балл", "max",
     1, None, 1),
    ("K7", "Стоимость", "price_trub", "тыс. руб.", "min",
     2, None, 1),
    ("K1", "Производительность CPU", "perf_index", "у.е.", "max",
     3, 25, 1),
    ("K2", "Объём ОЗУ", "ram_gb", "ГБ", "max", 4, 64, 1),
    ("K3", "Полезная ёмкость хранения", "usable_tb", "ТБ", "max",
     5, 4, 1),
    ("K5", "Масштабируемость", "scalability", "балл", "max",
     6, None, 1),
    ("K6", "Энергопотребление", "power_w", "Вт", "min",
     7, None, 1),
    ("K8", "Количество потоков", "threads", "шт.", "max",
     8, None, 0),
    ("K9", "Максимальный объём ОЗУ", "ram_max_gb", "ГБ", "max",
     9, None, 0),
    ("K10", "Ёмкость SSD", "ssd_usable_tb", "ТБ", "max",
     10, None, 0),
    ("K11", "Пропускная способность сети", "net_total_gbps",
     "Гбит/с", "max", 11, None, 0),
    ("K12", "Стоимость владения за 5 лет", "tco5_trub",
     "тыс. руб.", "min", 12, None, 0),
    ("K13", "Количество ядер", "cores", "шт.", "max",
     13, None, 0),
    ("K14", "Сетевых портов", "net_ports", "шт.", "max",
     14, None, 0),
    ("K15", "Избыточность дисков", "redundant", "0/1", "max",
     15, None, 0),
]

# название, показатель, условие, значение, признак действия
REQUIREMENTS = [
    ("Потоков CPU", "threads", ">=", 8, 1),
    ("ОЗУ, ГБ", "ram_gb", ">=", 32, 1),
    ("Полезная ёмкость, ТБ", "usable_tb", ">=", 2.0, 1),
    ("Ёмкость SSD, ТБ", "ssd_usable_tb", ">=", 0.48, 1),
    ("RAID с избыточностью", "redundant", ">=", 1, 1),
    ("Память ECC", "ecc", ">=", 1, 1),
    ("Сетевых портов", "net_ports", ">=", 2, 1),
    ("Резервный блок питания", "psu_redundant", ">=", 1, 0),
    ("Горячая замена дисков", "hot_swap", ">=", 1, 0),
    ("Удалённое управление (BMC)", "bmc", ">=", 1, 0),
    ("Гарантия, лет", "warranty_years", ">=", 3, 0),
    ("Мощность, Вт", "power_w", "<=", 400, 0),
    ("Стоимость, тыс. руб.", "price_trub", "<=", 2000, 0),
    ("Максимальный объём ОЗУ, ГБ", "ram_max_gb", ">=", 128, 0),
    ("Ядер CPU", "cores", ">=", 4, 0),
]

# журнал: название, логин автора, дата, номера серверов,
# изменённые веса, фильтр требований
TOWER = [1, 2, 3, 7, 8, 9, 10, 13]
RACK = [4, 5, 6, 11, 12, 14, 15]
CALCS = [
    ("Сервер БИС: варианты А–Г (основной расчёт)", "engineer",
     "2026-10-05 10:12", [1, 2, 3, 4], {}, 1),
    ("Все конфигурации каталога", "engineer", "2026-10-06 11:40",
     list(range(1, 17)), {}, 1),
    ("Только tower-серверы", "engineer2", "2026-10-08 09:25",
     TOWER, {}, 1),
    ("Стоечные серверы (при наличии стойки)", "belov",
     "2026-10-09 14:03", RACK, {}, 1),
    ("Приоритет стоимости", "gromova", "2026-10-13 16:20",
     [1, 2, 3, 4], {"K7": 0.6, "K4": 0.05, "K1": 0.1, "K2": 0.1,
                    "K3": 0.05, "K5": 0.05, "K6": 0.05}, 1),
    ("Равные веса критериев", "zaitseva", "2026-10-15 10:05",
     [1, 2, 3, 4],
     {k: 1 for k in ("K1", "K2", "K3", "K4", "K5", "K6", "K7")},
     1),
    ("Приоритет масштабируемости", "admin2", "2026-10-20 12:30",
     [1, 2, 3, 4], {"K5": 0.4, "K4": 0.2, "K7": 0.1, "K1": 0.1,
                    "K2": 0.1, "K3": 0.05, "K6": 0.05}, 1),
    ("Отечественные платформы и аналоги", "kuznetsov",
     "2026-10-22 15:45", [3, 8, 12, 13], {}, 1),
    ("Без фильтра требований", "engineer", "2026-10-27 09:50",
     [1, 2, 7, 16], {}, 0),
    ("Бюджет до 1 млн руб.", "filial1", "2026-10-29 11:15",
     [1, 2, 3, 5, 6, 7, 8, 11, 13, 16], {}, 1),
    ("Сравнение T360 и ST250 V3", "filial2", "2026-11-03 10:30",
     [3, 8], {}, 1),
    ("Линейка Lenovo ThinkSystem", "filial3", "2026-11-06 13:10",
     [4, 7, 8, 11], {}, 1),
    ("Линейка HPE ProLiant", "filial4", "2026-11-10 14:55",
     [2, 6, 9, 14], {}, 1),
    ("Линейка Dell PowerEdge", "filial5", "2026-11-17 09:35",
     [1, 3, 5, 10, 15], {}, 1),
    ("Приоритет надёжности и энергопотребления", "filial6",
     "2026-11-24 16:05", [1, 2, 3, 4],
     {"K4": 0.4, "K6": 0.2, "K7": 0.15, "K1": 0.1, "K2": 0.05,
      "K3": 0.05, "K5": 0.05}, 1),
]
# fmt: on


def seed_calculations(conn, user_ids):
    """Заполнение журнала расчётами, выполненными по методике."""
    rows = conn.execute("SELECT * FROM servers ORDER BY id_server")
    servers = {r["id_server"]: derive(r) for r in rows}
    base = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM criteria WHERE active = 1"
            " ORDER BY rank"
        )
    ]
    reqs = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM requirements WHERE active = 1"
        )
    ]
    for title, login, date, ids, ws, use_filter in CALCS:
        crit = [
            dict(c, weight=ws.get(c["code"], c["weight"]))
            for c in base
        ]
        res = evaluate(
            [servers[i] for i in ids],
            crit,
            reqs,
            bool(use_filter),
        )
        weights = {
            k: round(v, 4) for k, v in res["weights"].items()
        }
        cur = conn.execute(
            "INSERT INTO calculations(id_user, created_at, title,"
            " use_filter, weights_json, id_server)"
            " VALUES (?,?,?,?,?,?)",
            (
                user_ids[login],
                date,
                title,
                use_filter,
                json.dumps(weights, ensure_ascii=False),
                res["best"]["server"]["id_server"],
            ),
        )
        for r in res["ranking"] + res["excluded"]:
            conn.execute(
                "INSERT INTO calc_items(id_calculation, id_server,"
                " server_name, score, place, passed, reasons)"
                " VALUES (?,?,?,?,?,?,?)",
                (
                    cur.lastrowid,
                    r["server"]["id_server"],
                    r["server"]["name"],
                    r.get("score"),
                    r.get("place"),
                    int(r["passed"]),
                    "; ".join(r["failed"]),
                ),
            )


def init_db(path=None, force=False):
    path = path or DB_PATH
    if force and os.path.exists(path):
        os.remove(path)
    exists = os.path.exists(path)
    conn = connect(path)
    if exists:
        return conn
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        conn.executescript(f.read())
    user_ids = {}
    for login, pwd, name, role in USERS:
        cur = conn.execute(
            "INSERT INTO users(login, password_hash, full_name,"
            " role) VALUES (?,?,?,?)",
            (login, generate_password_hash(pwd), name, role),
        )
        user_ids[login] = cur.lastrowid
    cols = ", ".join(SERVER_FIELDS + ["id_user"])
    marks = ", ".join("?" * (len(SERVER_FIELDS) + 1))
    for row in SERVERS:
        conn.execute(
            f"INSERT INTO servers({cols}) VALUES ({marks})",
            row + (1,),
        )
    active = [c for c in CRITERIA if c[7]]
    weights = dict(
        zip(
            [c[0] for c in active],
            fishburn([c[5] for c in active]),
        )
    )
    for c in CRITERIA:
        conn.execute(
            "INSERT INTO criteria(code, name, field, unit,"
            " direction, rank, target, active, weight)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            c + (weights.get(c[0], 0),),
        )
    for r in REQUIREMENTS:
        conn.execute(
            "INSERT INTO requirements(name, field, op, value,"
            " active) VALUES (?,?,?,?,?)",
            r,
        )
    seed_calculations(conn, user_ids)
    conn.commit()
    return conn


if __name__ == "__main__":
    init_db(force=True).close()
    print("База данных создана:", DB_PATH)
