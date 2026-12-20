"""Модуль расчёта: производные показатели серверов
и многокритериальная оценка.

Метод: взвешенная аддитивная свёртка (метод взвешенной суммы)
с линейной нормализацией показателей и порогом насыщения.
Веса критериев по умолчанию рассчитываются по правилу Фишберна.
"""

RAID_LEVELS = {
    "none": "без RAID",
    "0": "RAID 0",
    "1": "RAID 1",
    "5": "RAID 5",
    "6": "RAID 6",
    "10": "RAID 10",
}

# Поля, по которым можно строить критерии и требования
FIELDS = {
    "perf_index": "Индекс производительности CPU, у.е.",
    "cores": "Количество ядер, шт.",
    "threads": "Количество потоков, шт.",
    "ram_gb": "Объём ОЗУ, ГБ",
    "ram_max_gb": "Максимальный объём ОЗУ, ГБ",
    "usable_tb": "Полезная ёмкость хранения, ТБ",
    "ssd_usable_tb": "Полезная ёмкость SSD, ТБ",
    "redundant": "Избыточность массивов (1 — да, 0 — нет)",
    "ecc": "Память ECC (1 — да, 0 — нет)",
    "net_ports": "Количество сетевых портов, шт.",
    "net_total_gbps": "Суммарная пропускная способность, Гбит/с",
    "reliability": "Надёжность, баллы 0–10",
    "scalability": "Масштабируемость, баллы 0–10",
    "psu_redundant": "Резервный блок питания (1 — да, 0 — нет)",
    "hot_swap": "Горячая замена дисков (1 — да, 0 — нет)",
    "bmc": "Удалённое управление BMC (1 — да, 0 — нет)",
    "warranty_years": "Гарантия, лет",
    "bays": "Количество отсеков для дисков, шт.",
    "power_w": "Энергопотребление, Вт",
    "price_trub": "Стоимость, тыс. руб.",
    "tco5_trub": "Стоимость владения за 5 лет, тыс. руб.",
}

ENERGY_TARIFF_RUB = 8.5  # руб./кВт·ч, проектное допущение
HOURS_PER_YEAR = 8760  # ч
TCO_YEARS = 5  # лет


def raid_usable(count, size_tb, raid):
    """Полезная ёмкость массива, ТБ, по уровню RAID."""
    count = int(count or 0)
    size_tb = float(size_tb or 0)
    if count <= 0 or size_tb <= 0:
        return 0.0
    if raid in ("1", "10"):
        return count // 2 * size_tb
    if raid == "5":
        return max(count - 1, 0) * size_tb
    if raid == "6":
        return max(count - 2, 0) * size_tb
    return (
        count * size_tb
    )  # без RAID или RAID 0 — без избыточности


def raid_redundant(count, raid):
    if int(count or 0) <= 0:
        return True  # массива нет — он не нарушает требование
    return raid in ("1", "5", "6", "10")


def derive(s):
    """Исходные и производные показатели сервера."""
    # Сохраняем id_server исходной записи для связи с результатом расчёта.
    d = dict(s)
    k_ht = 1.25 if d["threads"] > d["cores"] else 1.0
    # (4) индекс производительности P = N × f × k
    d["perf_index"] = round(d["cores"] * d["freq_ghz"] * k_ht, 2)
    d["ssd_usable_tb"] = round(
        raid_usable(d["ssd_count"], d["ssd_tb"], d["ssd_raid"]), 2
    )
    d["hdd_usable_tb"] = round(
        raid_usable(d["hdd_count"], d["hdd_tb"], d["hdd_raid"]), 2
    )
    # (5) полезная ёмкость V = V_ssd + V_hdd
    d["usable_tb"] = round(
        d["ssd_usable_tb"] + d["hdd_usable_tb"], 2
    )
    has_array = d["ssd_count"] + d["hdd_count"] > 0
    d["redundant"] = int(
        has_array
        and raid_redundant(d["ssd_count"], d["ssd_raid"])
        and raid_redundant(d["hdd_count"], d["hdd_raid"])
    )
    # (6) надёжность
    # R = 1·ECC + 2·RAID + 2·HS + 3·PSU + 1·BMC + 1·W
    d["reliability"] = (
        1 * d["ecc"]
        + 2 * d["redundant"]
        + 2 * d["hot_swap"]
        + 3 * d["psu_redundant"]
        + 1 * d["bmc"]
        + 1 * (1 if d["warranty_years"] >= 3 else 0)
    )
    # (7) масштабируемость
    # S = 5·min(1; RAMmax/1024) + 5·min(1; Nотс/12)
    d["scalability"] = round(
        5 * min(1, d["ram_max_gb"] / 1024)
        + 5 * min(1, d["bays"] / 12),
        1,
    )
    d["net_total_gbps"] = d["net_ports"] * d["net_speed_gbps"]
    # (8) стоимость владения, тыс. руб.
    # TCO = C + P·8760·T·Ц / 10^6
    energy = (
        d["power_w"]
        * HOURS_PER_YEAR
        * TCO_YEARS
        / 1000
        * ENERGY_TARIFF_RUB
        / 1000
    )
    d["energy5_trub"] = round(energy, 1)
    d["tco5_trub"] = round(d["price_trub"] + energy, 1)
    return d


def fishburn(ranks):
    """Правило Фишберна (9): w = 2(N − r + 1) / (N(N + 1))."""
    n = len(ranks)
    return [
        round(2 * (n - r + 1) / (n * (n + 1)), 4) for r in ranks
    ]


OPS = {
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "=": lambda a, b: a == b,
}


def check_requirements(d, requirements):
    """Список невыполненных действующих требований."""
    failed = []
    for r in requirements:
        if not r.get("active", 1):
            continue
        value = d.get(r["field"])
        if value is None or not OPS[r["op"]](value, r["value"]):
            failed.append(
                f'{r["name"]}: {value}'
                f' (нужно {r["op"]} {r["value"]:g})'
            )
    return failed


def evaluate(
    servers, criteria, requirements=None, use_filter=True
):
    """Многокритериальная оценка.

    servers — список словарей derive(); criteria — список словарей
    с ключами code, name, field, direction, weight, target.
    Возвращает словарь с весами, нормированными
    оценками и рейтингом.
    """
    if not servers:
        raise ValueError(
            "Не выбрано ни одного сервера для сравнения"
        )
    if not criteria:
        raise ValueError("Нет активных критериев оценки")
    total_w = sum(float(c["weight"]) for c in criteria)
    if total_w <= 0:
        raise ValueError(
            "Сумма весов критериев должна быть больше нуля"
        )
    weights = {
        c["code"]: float(c["weight"]) / total_w for c in criteria
    }

    rows = []
    for s in servers:
        failed = (
            check_requirements(s, requirements or [])
            if use_filter
            else []
        )
        rows.append(
            {"server": s, "failed": failed, "passed": not failed}
        )
    pool = [r for r in rows if r["passed"]] or []

    for c in criteria:
        f, t = c["field"], c.get("target")
        vals = [r["server"][f] for r in pool]
        if not vals:
            continue
        if c["direction"] == "max":
            capped = [min(v, t) if t else v for v in vals]
            best = max(capped)
        else:
            best = min(vals)
        for r in pool:
            v = r["server"][f]
            if c["direction"] == "max":
                v = min(v, t) if t else v
                n = v / best if best > 0 else 0.0
            else:
                n = best / v if v > 0 else 1.0
            r.setdefault("norm", {})[c["code"]] = round(n, 4)

    codes = [c["code"] for c in criteria]
    for r in pool:
        # (12) интегральная оценка F = 100 · Σ w_i · n_i
        total = sum(weights[k] * r["norm"][k] for k in codes)
        r["score"] = round(100 * total, 2)
    pool.sort(key=lambda r: r["score"], reverse=True)
    for place, r in enumerate(pool, 1):
        r["place"] = place
    excluded = [r for r in rows if not r["passed"]]
    return {
        "weights": weights,
        "ranking": pool,
        "excluded": excluded,
        "best": pool[0] if pool else None,
    }
