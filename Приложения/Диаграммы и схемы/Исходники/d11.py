"""Рисунок 7: оценки вариантов при разных весах (значения — из calc.py)."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Программа ServerSelect")


def scores(db_path):
    sys.path.insert(0, PROG)
    import calc
    import db
    conn = db.init_db(db_path)
    srv = {r["id"]: calc.derive(r) for r in conn.execute("SELECT * FROM servers")}
    base = [dict(r) for r in conn.execute("SELECT * FROM criteria WHERE active = 1 ORDER BY rank")]
    reqs = [dict(r) for r in conn.execute("SELECT * FROM requirements WHERE active = 1")]
    out = []
    for title in ["Сервер БИС: варианты А–Г (основной расчёт)", "Равные веса критериев",
                  "Приоритет стоимости", "Приоритет масштабируемости"]:
        ws = next(c[4] for c in db.CALCS if c[0] == title)
        crit = [dict(c, weight=ws.get(c["code"], c["weight"])) for c in base]
        r = calc.evaluate([srv[i] for i in (1, 2, 3, 4)], crit, reqs)
        out.append({x["server"]["name"]: x["score"] for x in r["ranking"]})
    return out


def build(png, db_path):
    data = scores(db_path)
    names = ["Dell PowerEdge T360", "Lenovo ThinkSystem SR650 V3", "HPE ProLiant ML30 Gen11"]
    colors = ["#135E75", "#E07B39", "#8FB8C6"]
    groups = ["Базовый\n(веса Фишберна)", "Равные веса", "Приоритет\nстоимости\n(K7 = 0,6)",
              "Приоритет\nмасштабируемости\n(K5 = 0,4)"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})
    fig, ax = plt.subplots(figsize=(16, 7.2), dpi=100)
    bw = 0.26
    for k, (n, col) in enumerate(zip(names, colors)):
        xs = [g + (k - 1) * bw for g in range(len(groups))]
        vals = [d[n] for d in data]
        bars = ax.bar(xs, vals, bw, color=col, label=n, zorder=2)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.2f}".replace(".", ","),
                    ha="center", va="bottom", fontsize=11.5)
    ax.set_xticks(range(len(groups)), groups)
    ax.set_ylim(0, 105)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("F, баллы")
    ax.grid(axis="y", color="#dddddd", zorder=0)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.12), ncol=3, frameon=False)
    fig.tight_layout()
    fig.savefig(png, dpi=100, facecolor="white")
    plt.close(fig)
    return data
