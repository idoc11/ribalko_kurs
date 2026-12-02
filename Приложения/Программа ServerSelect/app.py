"""ИС «Выбор конфигурации сервера для БИС районной библиотеки».

Веб-приложение на Flask + SQLite.
Запуск: python app.py, адрес http://127.0.0.1:5000
"""

import csv
import hmac
import io
import json
import math
import os
import secrets
import sqlite3
from functools import wraps
from urllib.parse import urlsplit

from flask import (
    Flask,
    Response,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)

import calc
import db

app = Flask(__name__)
# ключ подписи сессии: из переменной среды или случайный
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY"
) or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["CSRF_ENABLED"] = True
app.config["DB_PATH"] = db.DB_PATH


# ---------- служебные функции ----------


def csrf_token():
    """Токен защиты форм от подделки запроса (CSRF)."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


@app.before_request
def check_csrf():
    if request.method != "POST" or not app.config["CSRF_ENABLED"]:
        return
    token = session.get("csrf", "")
    sent = request.form.get("csrf_token", "")
    # пустой токен не принимается: иначе "" совпадёт с ""
    if not token or not hmac.compare_digest(
        sent.encode(), token.encode()
    ):
        abort(400)


def parse_float(raw):
    """Число из формы; запятая допускается, inf и nan — нет."""
    value = float(str(raw).strip().replace(",", "."))
    if not math.isfinite(value):
        raise ValueError
    return value


def local_url(target, default):
    """Адрес перехода только внутри системы."""
    parts = urlsplit(target or "")
    if parts.netloc and parts.netloc != request.host:
        return default
    if not parts.path.startswith("/") or "\\" in target:
        return default
    if parts.path.startswith("//"):
        return default
    return parts.path + ("?" + parts.query if parts.query else "")


def get_db():
    if "db" not in g:
        g.db = db.init_db(app.config["DB_PATH"])
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def current_user():
    uid = session.get("user_id")
    if uid is None:
        return None
    return (
        get_db()
        .execute("SELECT * FROM users WHERE id = ?", (uid,))
        .fetchone()
    )


@app.context_processor
def inject_user():
    return {
        "user": current_user(),
        "fields": calc.FIELDS,
        "raid_levels": calc.RAID_LEVELS,
        "csrf_token": csrf_token,
    }


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            flash("Войдите в систему", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user()["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def load_servers(only_ids=None):
    rows = (
        get_db()
        .execute("SELECT * FROM servers ORDER BY name")
        .fetchall()
    )
    servers = [calc.derive(r) for r in rows]
    if only_ids is not None:
        servers = [s for s in servers if s["id"] in only_ids]
    return servers


def load_criteria(active_only=True):
    sql = (
        "SELECT * FROM criteria"
        + (" WHERE active = 1" if active_only else "")
        + " ORDER BY rank"
    )
    return [dict(r) for r in get_db().execute(sql)]


def load_requirements():
    return [
        dict(r)
        for r in get_db().execute(
            "SELECT * FROM requirements ORDER BY id"
        )
    ]


# ---------- вход и выход ----------


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_ = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        if not login_ or not password:
            flash("Введите логин и пароль", "error")
            return render_template("login.html", login=login_)
        row = (
            get_db()
            .execute(
                "SELECT * FROM users WHERE login = ?", (login_,)
            )
            .fetchone()
        )
        if row is None or not check_password_hash(
            row["password_hash"], password
        ):
            flash("Неверный логин или пароль", "error")
            return render_template("login.html", login=login_)
        session.clear()
        session["user_id"] = row["id"]
        flash(f"Добро пожаловать, {row['full_name']}", "ok")
        target = request.args.get("next", "")
        # переход только на страницы этого же сайта
        target = local_url(target, url_for("servers"))
        return redirect(target)
    return render_template("login.html", login="")


@app.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы", "ok")
    return redirect(url_for("login"))


# ---------- серверные конфигурации ----------


@app.route("/")
@login_required
def servers():
    q = request.args.get("q", "").strip()
    ff = request.args.get("ff", "")
    items = load_servers()
    if q:
        ql = q.lower()
        items = [
            s
            for s in items
            if ql in s["name"].lower()
            or ql in s["cpu_model"].lower()
            or ql in s["vendor"].lower()
        ]
    if ff:
        items = [s for s in items if s["form_factor"] == ff]
    forms = sorted({s["form_factor"] for s in load_servers()})
    return render_template(
        "servers.html", items=items, q=q, ff=ff, forms=forms
    )


def parse_server_form(form):
    """Проверка данных формы. Возвращает (данные, ошибки)."""
    errors, data = [], {}
    # наибольшая длина — как в схеме БД (schema.sql)
    text_fields = {
        "name": ("Название", 100),
        "vendor": ("Производитель", 60),
        "form_factor": ("Форм-фактор", 20),
        "cpu_model": ("Процессор", 60),
    }
    for key, (title, size) in text_fields.items():
        value = form.get(key, "").strip()
        if not value:
            errors.append(f"Поле «{title}» не заполнено")
        elif len(value) > size:
            errors.append(
                f"Поле «{title}» длиннее {size} символов"
            )
        data[key] = value
    int_fields = {
        "cores": ("Ядер", 1, 256),
        "threads": ("Потоков", 1, 512),
        "ram_gb": ("ОЗУ, ГБ", 1, 8192),
        "ram_max_gb": ("Макс. ОЗУ, ГБ", 1, 16384),
        "ssd_count": ("Количество SSD", 0, 48),
        "hdd_count": ("Количество HDD", 0, 48),
        "bays": ("Отсеков", 0, 64),
        "net_ports": ("Сетевых портов", 0, 16),
        "net_speed_gbps": ("Скорость порта", 1, 400),
        "warranty_years": ("Гарантия, лет", 0, 10),
        "power_w": ("Мощность, Вт", 1, 5000),
    }
    for key, (title, lo, hi) in int_fields.items():
        raw = form.get(key, "").strip()
        try:
            value = int(raw)
            if not lo <= value <= hi:
                raise ValueError
            data[key] = value
        except ValueError:
            errors.append(
                f"Поле «{title}»: нужно целое число"
                f" от {lo} до {hi}"
            )
            data[key] = raw
    float_fields = {
        "freq_ghz": ("Частота, ГГц", 0.1, 10),
        "ssd_tb": ("Объём SSD, ТБ", 0, 100),
        "hdd_tb": ("Объём HDD, ТБ", 0, 100),
        "price_trub": ("Стоимость", 1, 100000),
    }
    for key, (title, lo, hi) in float_fields.items():
        raw = form.get(key, "").strip().replace(",", ".")
        try:
            value = float(raw)
            if not lo <= value <= hi:
                raise ValueError
            data[key] = value
        except ValueError:
            errors.append(
                f"Поле «{title}»: нужно число от {lo:g} до {hi:g}"
            )
            data[key] = raw
    for key in ("ssd_raid", "hdd_raid"):
        data[key] = form.get(key, "none")
        if data[key] not in calc.RAID_LEVELS:
            errors.append("Неизвестный уровень RAID")
    for key in (
        "psu_redundant",
        "hot_swap",
        "bmc",
        "ecc",
        "in_compare",
    ):
        data[key] = 1 if form.get(key) else 0
    data["pros"] = form.get("pros", "").strip()[:300]
    data["cons"] = form.get("cons", "").strip()[:300]
    if not errors:
        if data["threads"] < data["cores"]:
            errors.append(
                "Потоков не может быть меньше, чем ядер"
            )
        if data["ram_max_gb"] < data["ram_gb"]:
            errors.append(
                "Максимальный объём ОЗУ меньше установленного"
            )
        disks = data["ssd_count"] + data["hdd_count"]
        if disks > data["bays"]:
            errors.append(
                f"Дисков ({disks}) больше, чем отсеков"
                f" ({data['bays']})"
            )
        for kind in ("ssd", "hdd"):
            n, raid = data[f"{kind}_count"], data[f"{kind}_raid"]
            need = {"1": 2, "5": 3, "6": 4, "10": 4}.get(raid, 0)
            if n and n < need:
                errors.append(
                    f"Для {calc.RAID_LEVELS[raid]} нужно не менее"
                    f" {need} дисков ({kind.upper()})"
                )
            if n and data[f"{kind}_tb"] == 0:
                errors.append(
                    f"Указано {n} дисков {kind.upper()},"
                    " но не указан их объём"
                )
            if raid == "10" and n % 2:
                errors.append(
                    "Для RAID 10 нужно чётное число"
                    f" дисков ({kind.upper()})"
                )
    return data, errors


@app.route("/server/new", methods=["GET", "POST"])
@app.route("/server/<int:sid>/edit", methods=["GET", "POST"])
@login_required
def server_form(sid=None):
    conn = get_db()
    server = None
    if sid is not None:
        server = conn.execute(
            "SELECT * FROM servers WHERE id = ?", (sid,)
        ).fetchone()
        if server is None:
            abort(404)
    if request.method == "POST":
        data, errors = parse_server_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return (
                render_template(
                    "server_form.html", s=data, sid=sid
                ),
                400,
            )
        fields = db.SERVER_FIELDS
        try:
            if sid is None:
                cur = conn.execute(
                    "INSERT INTO servers("
                    + ", ".join(fields)
                    + ", created_by)"
                    " VALUES "
                    f"({', '.join('?' * len(fields))}, ?)",
                    [data[f] for f in fields]
                    + [session["user_id"]],
                )
                sid = cur.lastrowid
                flash("Конфигурация добавлена", "ok")
            else:
                conn.execute(
                    "UPDATE servers SET "
                    + ", ".join(f + " = ?" for f in fields)
                    + ", updated_at = CURRENT_TIMESTAMP"
                    " WHERE id = ?",
                    [data[f] for f in fields] + [sid],
                )
                flash("Изменения сохранены", "ok")
            conn.commit()
        except sqlite3.IntegrityError:
            flash(
                "Конфигурация с таким названием уже существует",
                "error",
            )
            return (
                render_template(
                    "server_form.html", s=data, sid=sid
                ),
                400,
            )
        return redirect(url_for("server_view", sid=sid))
    return render_template(
        "server_form.html",
        s=dict(server) if server else {},
        sid=sid,
    )


@app.route("/server/<int:sid>")
@login_required
def server_view(sid):
    found = load_servers([sid])
    if not found:
        abort(404)
    s = found[0]
    failed = calc.check_requirements(s, load_requirements())
    return render_template("server_view.html", s=s, failed=failed)


@app.route("/server/<int:sid>/toggle", methods=["POST"])
@login_required
def server_toggle(sid):
    conn = get_db()
    cur = conn.execute(
        "UPDATE servers SET in_compare = 1 - in_compare"
        " WHERE id = ?",
        (sid,),
    )
    if cur.rowcount == 0:
        abort(404)
    conn.commit()
    return redirect(
        local_url(request.referrer, url_for("servers"))
    )


@app.route("/server/<int:sid>/delete", methods=["POST"])
@admin_required
def server_delete(sid):
    conn = get_db()
    conn.execute("DELETE FROM servers WHERE id = ?", (sid,))
    conn.commit()
    flash("Конфигурация удалена", "ok")
    return redirect(url_for("servers"))


# ---------- критерии и требования ----------


@app.route("/criteria", methods=["GET", "POST"])
@login_required
def criteria():
    conn = get_db()
    if request.method == "POST":
        if current_user()["role"] != "admin":
            abort(403)
        action = request.form.get("action")
        rows = load_criteria(active_only=False)
        if action == "fishburn":
            active = [c for c in rows if c["active"]]
            ranks = sorted(
                range(len(active)),
                key=lambda i: active[i]["rank"],
            )
            weights = calc.fishburn(
                [ranks.index(i) + 1 for i in range(len(active))]
            )
            for c, w in zip(active, weights):
                conn.execute(
                    "UPDATE criteria SET weight = ? WHERE id = ?",
                    (w, c["id"]),
                )
            conn.commit()
            flash("Веса пересчитаны по правилу Фишберна", "ok")
            return redirect(url_for("criteria"))
        errors = []
        for c in rows:
            cid = c["id"]
            try:
                weight = parse_float(
                    request.form.get(f"weight_{cid}", "")
                )
                rank = int(request.form.get(f"rank_{cid}", ""))
                t_raw = request.form.get(
                    f"target_{cid}", ""
                ).strip()
                target = parse_float(t_raw) if t_raw else None
                if (
                    not 0 <= weight <= 1000
                    or rank < 1
                    or (target is not None and target <= 0)
                ):
                    raise ValueError
            except ValueError:
                errors.append(
                    f"Критерий {c['code']}: вес от 0 до 1000,"
                    " ранг ≥ 1, порог > 0"
                )
                continue
            direction = request.form.get(
                f"dir_{cid}", c["direction"]
            )
            if direction not in ("max", "min"):
                direction = c["direction"]
            active = 1 if request.form.get(f"active_{cid}") else 0
            conn.execute(
                "UPDATE criteria SET weight=?, rank=?, target=?,"
                " direction=?, active=? "
                "WHERE id=?",
                (weight, rank, target, direction, active, cid),
            )
        new_name = request.form.get("new_name", "").strip()
        if new_name:
            field = request.form.get("new_field")
            new_dir = request.form.get("new_dir", "max")
            if field not in calc.FIELDS:
                errors.append(
                    "Выберите показатель для нового критерия"
                )
            elif new_dir not in ("max", "min"):
                errors.append(
                    "Выберите направление для нового критерия"
                )
            else:
                code = "K" + str(
                    max(int(c["code"][1:]) for c in rows) + 1
                )
                conn.execute(
                    "INSERT INTO criteria(code, name, field,"
                    " unit,"
                    " direction, rank, weight)"
                    " VALUES (?,?,?,?,?,?,?)",
                    (
                        code,
                        new_name[:60],
                        field,
                        request.form.get("new_unit", "")[:20],
                        new_dir,
                        len(rows) + 1,
                        0.05,
                    ),
                )
        if errors:
            conn.rollback()
            for e in errors:
                flash(e, "error")
        else:
            conn.commit()
            flash("Критерии сохранены", "ok")
        return redirect(url_for("criteria"))
    rows = load_criteria(active_only=False)
    total = sum(c["weight"] for c in rows if c["active"]) or 1
    return render_template(
        "criteria.html",
        rows=rows,
        total=total,
        reqs=load_requirements(),
    )


@app.route("/requirements", methods=["POST"])
@admin_required
def requirements_save():
    conn = get_db()
    for r in load_requirements():
        raw = request.form.get(f"req_{r['id']}", "")
        active = (
            1 if request.form.get(f"ractive_{r['id']}") else 0
        )
        try:
            conn.execute(
                "UPDATE requirements SET value = ?, active = ?"
                " WHERE id = ?",
                (parse_float(raw), active, r["id"]),
            )
        except ValueError:
            flash(
                f"Требование «{r['name']}»: нужно число", "error"
            )
            conn.rollback()
            return redirect(url_for("criteria"))
    conn.commit()
    flash("Минимальные требования сохранены", "ok")
    return redirect(url_for("criteria"))


# ---------- структура базы данных ----------

TABLES = [
    "users",
    "servers",
    "criteria",
    "requirements",
    "calculations",
    "calc_items",
]


@app.route("/schema")
@login_required
def schema():
    """Структура таблиц, связи и число записей (из SQLite)."""
    conn = get_db()
    tables = []
    for name in TABLES:
        cols = conn.execute(
            f"PRAGMA table_info({name})"
        ).fetchall()
        fks = conn.execute(
            f"PRAGMA foreign_key_list({name})"
        ).fetchall()
        fk_map = {
            f["from"]: f"{f['table']}.{f['to']}" for f in fks
        }
        count = conn.execute(
            f"SELECT COUNT(*) FROM {name}"
        ).fetchone()[0]
        tables.append(
            {
                "name": name,
                "cols": cols,
                "fk": fk_map,
                "count": count,
            }
        )
    return render_template("schema.html", tables=tables)


# ---------- сравнение и выбор ----------


def run_comparison(form):
    ids = [int(x) for x in form.getlist("ids") if x.isdigit()]
    crit = load_criteria()
    # веса можно изменить только для текущего расчёта
    for c in crit:
        raw = form.get(f"w_{c['id']}")
        if raw in (None, ""):
            continue
        try:
            c["weight"] = parse_float(raw)
        except ValueError:
            raise ValueError(
                f"Вес критерия {c['code']}: нужно число"
            ) from None
        if not 0 <= c["weight"] <= 1000:
            raise ValueError(
                f"Вес критерия {c['code']}: число от 0 до 1000"
            )
    use_filter = form.get("use_filter", "1") == "1"
    result = calc.evaluate(
        load_servers(ids), crit, load_requirements(), use_filter
    )
    return ids, crit, use_filter, result


@app.route("/compare", methods=["GET", "POST"])
@login_required
def compare():
    servers_all = load_servers()
    crit = load_criteria()
    if request.method == "GET" and not request.args.get("run"):
        return render_template(
            "compare.html",
            servers=servers_all,
            crit=crit,
            result=None,
            ids=[s["id"] for s in servers_all if s["in_compare"]],
            use_filter=True,
        )
    form = (
        request.form if request.method == "POST" else request.args
    )
    try:
        ids, crit, use_filter, result = run_comparison(form)
    except ValueError as exc:
        flash(str(exc), "error")
        return (
            render_template(
                "compare.html",
                servers=servers_all,
                crit=crit,
                result=None,
                ids=[
                    int(x)
                    for x in form.getlist("ids")
                    if x.isdigit()
                ],
                use_filter=True,
            ),
            400,
        )
    # сохранение изменяет данные — только запросом POST
    if (
        request.method == "POST"
        and form.get("save")
        and result["best"]
    ):
        conn = get_db()
        title = (
            form.get("title", "").strip() or "Расчёт без названия"
        )
        cur = conn.execute(
            "INSERT INTO calculations(user_id, title,"
            " use_filter, weights_json, best_server_id)"
            " VALUES (?,?,?,?,?)",
            (
                session["user_id"],
                title[:120],
                int(use_filter),
                json.dumps(
                    {
                        c["code"]: round(
                            result["weights"][c["code"]], 4
                        )
                        for c in crit
                    },
                    ensure_ascii=False,
                ),
                result["best"]["server"]["id"],
            ),
        )
        for r in result["ranking"] + result["excluded"]:
            conn.execute(
                "INSERT INTO calc_items(calc_id, server_id,"
                " server_name, score, place,"
                " passed, reasons) VALUES (?,?,?,?,?,?,?)",
                (
                    cur.lastrowid,
                    r["server"]["id"],
                    r["server"]["name"],
                    r.get("score"),
                    r.get("place"),
                    int(r["passed"]),
                    "; ".join(r["failed"]),
                ),
            )
        conn.commit()
        flash("Результат расчёта сохранён в журнале", "ok")
    return render_template(
        "compare.html",
        servers=servers_all,
        crit=crit,
        result=result,
        ids=ids,
        use_filter=use_filter,
    )


# ---------- журнал расчётов и отчёт ----------


@app.route("/history")
@login_required
def history():
    rows = (
        get_db()
        .execute(
            "SELECT c.*, u.full_name, s.name AS best_name, "
            "(SELECT MAX(score) FROM calc_items i"
            " WHERE i.calc_id = c.id) AS best_score "
            "FROM calculations c "
            "JOIN users u ON u.id = c.user_id "
            "LEFT JOIN servers s ON s.id = c.best_server_id "
            "ORDER BY c.id DESC"
        )
        .fetchall()
    )
    return render_template("history.html", rows=rows)


@app.route("/history/<int:cid>")
@login_required
def history_view(cid):
    conn = get_db()
    calc_row = conn.execute(
        "SELECT c.*, u.full_name FROM calculations c "
        "JOIN users u "
        "ON u.id = c.user_id WHERE c.id = ?",
        (cid,),
    ).fetchone()
    if calc_row is None:
        abort(404)
    items = conn.execute(
        "SELECT * FROM calc_items WHERE calc_id = ? "
        "ORDER BY passed DESC, place",
        (cid,),
    ).fetchall()
    weights = json.loads(calc_row["weights_json"])
    return render_template(
        "history_view.html",
        c=calc_row,
        items=items,
        weights=weights,
    )


@app.route("/history/<int:cid>/csv")
@login_required
def history_csv(cid):
    items = (
        get_db()
        .execute(
            "SELECT * FROM calc_items WHERE calc_id = ? "
            "ORDER BY passed DESC, place",
            (cid,),
        )
        .fetchall()
    )
    if not items:
        abort(404)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(
        [
            "Место",
            "Конфигурация",
            "Оценка",
            "Соответствует требованиям",
            "Причины",
        ]
    )
    for i in items:
        w.writerow(
            [
                i["place"] or "-",
                i["server_name"],
                (
                    ""
                    if i["score"] is None
                    else str(i["score"]).replace(".", ",")
                ),
                "да" if i["passed"] else "нет",
                i["reasons"] or "",
            ]
        )
    return Response(
        "﻿" + buf.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; "
            f"filename=calc_{cid}.csv"
        },
    )


# ---------- пользователи (администратор) ----------


@app.route("/users", methods=["GET", "POST"])
@admin_required
def users():
    conn = get_db()
    if request.method == "POST":
        login_ = request.form.get("login", "").strip()
        name = request.form.get("full_name", "").strip()
        pwd = request.form.get("password", "")
        role = request.form.get("role", "engineer")
        if (
            not login_
            or not name
            or len(login_) > 30
            or len(name) > 100
            or len(pwd) < 8
            or role not in ("admin", "engineer")
        ):
            flash(
                "Заполните все поля; пароль — не короче"
                " 8 символов, логин — до 30, ФИО — до 100",
                "error",
            )
        else:
            try:
                conn.execute(
                    "INSERT INTO users(login, password_hash,"
                    " full_name, role) "
                    "VALUES (?,?,?,?)",
                    (
                        login_,
                        generate_password_hash(pwd),
                        name,
                        role,
                    ),
                )
                conn.commit()
                flash("Пользователь добавлен", "ok")
            except sqlite3.IntegrityError:
                flash("Логин уже занят", "error")
        return redirect(url_for("users"))
    rows = conn.execute(
        "SELECT id, login, full_name, role FROM users ORDER BY id"
    ).fetchall()
    return render_template("users.html", rows=rows)


@app.errorhandler(400)
def bad_request(_e):
    return (
        render_template(
            "error.html",
            code=400,
            text="Форма устарела или отправлена с другого"
            " сайта. Обновите страницу и повторите действие",
        ),
        400,
    )


@app.errorhandler(403)
def forbidden(_e):
    return (
        render_template(
            "error.html",
            code=403,
            text="Недостаточно прав для выполнения действия",
        ),
        403,
    )


@app.errorhandler(404)
def not_found(_e):
    return (
        render_template(
            "error.html",
            code=404,
            text="Страница или запись не найдена",
        ),
        404,
    )


@app.errorhandler(500)
def server_error(_e):
    return (
        render_template(
            "error.html",
            code=500,
            text="Внутренняя ошибка. Повторите действие",
        ),
        500,
    )


if __name__ == "__main__":
    db.init_db().close()
    print("Откройте в браузере: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
