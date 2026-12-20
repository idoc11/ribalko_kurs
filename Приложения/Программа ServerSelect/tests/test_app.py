"""Функциональные тесты ИС «Выбор сервера для БИС»
(unittest + тестовый клиент Flask).

Запуск из папки app:  python -m unittest -v tests.test_app
Каждый тест работает с отдельной временной копией базы данных.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import app as webapp  # noqa: E402
import calc  # noqa: E402
import db  # noqa: E402

NEW_SERVER = {
    "name": "Тестовый сервер",
    "vendor": "Тест",
    "form_factor": "Tower",
    "cpu_model": "Intel Xeon E-2488",
    "cores": "8",
    "threads": "16",
    "freq_ghz": "3,2",
    "ram_gb": "64",
    "ram_max_gb": "128",
    "ssd_count": "2",
    "ssd_tb": "0.96",
    "ssd_raid": "1",
    "hdd_count": "4",
    "hdd_tb": "4",
    "hdd_raid": "10",
    "bays": "8",
    "net_ports": "2",
    "net_speed_gbps": "1",
    "power_w": "170",
    "warranty_years": "3",
    "price_trub": "900",
    "ecc": "on",
    "psu_redundant": "on",
    "hot_swap": "on",
    "bmc": "on",
}


class BaseCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.remove(self.path)
        db.init_db(self.path).close()
        webapp.app.config.update(TESTING=True, DB_PATH=self.path)
        self.client = webapp.app.test_client()

    def tearDown(self):
        os.remove(self.path)

    def login(self, login="engineer", password="Engineer2026!"):
        return self.client.post(
            "/login",
            data={"login": login, "password": password},
            follow_redirects=True,
        )

    def text(self, resp):
        return resp.get_data(as_text=True)


class TestAuth(BaseCase):
    def test_01_login_ok(self):
        r = self.login()
        self.assertIn("Серверные конфигурации", self.text(r))

    def test_02_login_wrong_password(self):
        r = self.login(password="wrong")
        self.assertIn("Неверный логин или пароль", self.text(r))

    def test_03_login_empty(self):
        r = self.client.post(
            "/login", data={"login": "", "password": ""}
        )
        self.assertIn("Введите логин и пароль", self.text(r))

    def test_04_no_access_without_login(self):
        r = self.client.get("/compare")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])

    def test_05_engineer_cannot_open_users(self):
        self.login()
        self.assertEqual(
            self.client.get("/users").status_code, 403
        )


class TestServers(BaseCase):
    def test_06_list_has_16_configs(self):
        self.login()
        r = self.client.get("/")
        self.assertIn("<small>16</small>", self.text(r))

    def test_07_search(self):
        self.login()
        r = self.client.get("/?q=E-2488")
        t = self.text(r)
        self.assertIn("Dell PowerEdge T360", t)
        self.assertNotIn("HPE ProLiant ML30 Gen11", t)

    def test_08_add_server(self):
        self.login()
        r = self.client.post(
            "/server/new", data=NEW_SERVER, follow_redirects=True
        )
        t = self.text(r)
        self.assertIn("Конфигурация добавлена", t)
        self.assertIn("8.96 ТБ", t)

    def test_09_add_server_empty_name(self):
        self.login()
        data = dict(NEW_SERVER, name="")
        r = self.client.post("/server/new", data=data)
        self.assertEqual(r.status_code, 400)
        self.assertIn(
            "Поле «Название» не заполнено", self.text(r)
        )

    def test_10_add_server_letters_in_number(self):
        self.login()
        r = self.client.post(
            "/server/new", data=dict(NEW_SERVER, ram_gb="много")
        )
        self.assertIn(
            "Поле «ОЗУ, ГБ»: нужно целое число", self.text(r)
        )

    def test_11_add_server_bad_raid(self):
        self.login()
        r = self.client.post(
            "/server/new", data=dict(NEW_SERVER, hdd_count="3")
        )
        self.assertIn(
            "Для RAID 10 нужно не менее 4 дисков", self.text(r)
        )

    def test_12_duplicate_name(self):
        self.login()
        r = self.client.post(
            "/server/new",
            data=dict(NEW_SERVER, name="Dell PowerEdge T360"),
        )
        self.assertIn("уже существует", self.text(r))

    def test_13_edit_server(self):
        self.login()
        data = dict(
            NEW_SERVER,
            name="Dell PowerEdge T360",
            price_trub="999",
        )
        r = self.client.post(
            "/server/3/edit", data=data, follow_redirects=True
        )
        self.assertIn("999 тыс. руб.", self.text(r))

    def test_14_delete_only_admin(self):
        self.login()
        self.assertEqual(
            self.client.post("/server/1/delete").status_code, 403
        )
        self.client.get("/logout")
        self.login("admin", "Admin2026!")
        r = self.client.post(
            "/server/1/delete", follow_redirects=True
        )
        self.assertIn("Конфигурация удалена", self.text(r))

    def test_15_not_found(self):
        self.login()
        self.assertEqual(
            self.client.get("/server/999").status_code, 404
        )


class TestCalculation(BaseCase):
    def test_16_formulas(self):
        conn = db.connect(self.path)
        s = calc.derive(
            conn.execute(
                "SELECT * FROM servers WHERE id_server = 3"
            ).fetchone()
        )
        conn.close()
        self.assertEqual(s["perf_index"], 32.0)  # 8 × 3,2 × 1,25
        self.assertEqual(s["usable_tb"], 8.96)  # 0,96 + 4/2·4
        self.assertEqual(s["reliability"], 10)
        self.assertEqual(s["scalability"], 4.0)

    def test_17_fishburn(self):
        self.assertEqual(
            calc.fishburn([1, 2, 3]), [0.5, 0.3333, 0.1667]
        )

    def test_18_compare_four_variants(self):
        self.login()
        r = self.client.post(
            "/compare",
            data={"ids": ["1", "2", "3", "4"], "use_filter": "1"},
        )
        t = self.text(r)
        self.assertIn(
            "Оптимальная конфигурация: <b>Dell PowerEdge T360</b> — 85.15",
            t,
        )
        self.assertIn("Исключены по минимальным требованиям", t)

    def test_19_compare_nothing_selected(self):
        self.login()
        r = self.client.post("/compare", data={"use_filter": "1"})
        self.assertEqual(r.status_code, 400)
        self.assertIn(
            "Не выбрано ни одного сервера", self.text(r)
        )

    def test_20_zero_weights(self):
        self.login()
        data = {"ids": ["2", "3"], "use_filter": "1"}
        data.update({f"w_{i}": "0" for i in range(1, 8)})
        r = self.client.post("/compare", data=data)
        self.assertIn(
            "Сумма весов критериев должна быть больше нуля",
            self.text(r),
        )

    def test_21_price_priority_changes_result(self):
        self.login()
        data = {
            "ids": ["2", "3", "4"],
            "use_filter": "1",
            "w_1": "0.05",
            "w_2": "0.6",
            "w_3": "0.1",
            "w_4": "0.1",
            "w_5": "0.05",
            "w_6": "0.05",
            "w_7": "0.05",
        }
        r = self.client.post("/compare", data=data)
        self.assertIn(
            "Оптимальная конфигурация: <b>HPE ProLiant ML30 Gen11</b>",
            self.text(r),
        )

    def test_22_save_and_report(self):
        self.login()
        self.client.post(
            "/compare",
            data={
                "ids": ["1", "2", "3", "4"],
                "use_filter": "1",
                "save": "1",
                "title": "Тест",
            },
        )
        t = self.text(self.client.get("/history"))
        self.assertIn("Тест", t)
        self.assertIn("Dell PowerEdge T360", t)
        # 15 расчётов в журнале заполнены заранее, новый — 16-й
        csv_resp = self.client.get("/history/16/csv")
        self.assertIn(
            "Dell PowerEdge T360;85,15",
            csv_resp.get_data(as_text=True),
        )

    def test_23_admin_changes_weights(self):
        self.login("admin", "Admin2026!")
        r = self.client.post(
            "/criteria",
            data={"action": "fishburn"},
            follow_redirects=True,
        )
        self.assertIn(
            "Веса пересчитаны по правилу Фишберна", self.text(r)
        )

    def test_24_engineer_cannot_save_criteria(self):
        self.login()
        self.assertEqual(
            self.client.post(
                "/criteria", data={"action": "save"}
            ).status_code,
            403,
        )

    def test_25_admin_adds_user(self):
        self.login("admin", "Admin2026!")
        r = self.client.post(
            "/users",
            data={
                "login": "ivanov",
                "full_name": "Иванов И. И.",
                "password": "12345678",
                "role": "engineer",
            },
            follow_redirects=True,
        )
        self.assertIn("Пользователь добавлен", self.text(r))
        r = self.client.post(
            "/users",
            data={
                "login": "x",
                "full_name": "X",
                "password": "123",
                "role": "engineer",
            },
            follow_redirects=True,
        )
        self.assertIn(
            "пароль — не короче 8 символов", self.text(r)
        )


class TestReview(BaseCase):
    def test_26_weight_not_number(self):
        self.login()
        r = self.client.post(
            "/compare",
            data={
                "ids": ["2", "3"],
                "use_filter": "1",
                "w_1": "abc",
            },
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn(
            "Вес критерия K4: нужно число", self.text(r)
        )

    def test_27_no_external_redirect(self):
        r = self.client.post(
            "/login?next=https://evil.example",
            data={
                "login": "engineer",
                "password": "Engineer2026!",
            },
        )
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/"))

    def test_28_disks_without_size(self):
        self.login()
        r = self.client.post(
            "/server/new", data=dict(NEW_SERVER, ssd_tb="0")
        )
        self.assertIn("не указан их объём", self.text(r))


class TestData(BaseCase):
    def test_29_text_too_long(self):
        self.login()
        r = self.client.post(
            "/server/new",
            data=dict(NEW_SERVER, name="Сервер" * 20),
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("длиннее 100 символов", self.text(r))

    def test_30_schema_page(self):
        self.login()
        t = self.text(self.client.get("/schema"))
        for name in (
            "users",
            "servers",
            "criteria",
            "requirements",
            "calculations",
            "calc_items",
        ):
            self.assertIn(name, t)
        self.assertIn("ВК → users.id_user", t)

    def test_31_each_table_has_15_rows(self):
        conn = db.connect(self.path)
        for name in (
            "users",
            "servers",
            "criteria",
            "requirements",
            "calculations",
            "calc_items",
        ):
            n = conn.execute(
                f"SELECT COUNT(*) FROM {name}"
            ).fetchone()[0]
            self.assertGreaterEqual(n, 15, name)
        conn.close()

    def test_32_inactive_requirement_ignored(self):
        self.login("admin", "Admin2026!")
        conn = db.connect(self.path)
        reqs = conn.execute(
            "SELECT * FROM requirements"
        ).fetchall()
        conn.close()
        data = {f"req_{r['id_requirement']}": str(r["value"]) for r in reqs}
        # оставить действующим только требование к потокам
        data["ractive_1"] = "on"
        self.client.post("/requirements", data=data)
        r = self.client.post(
            "/compare",
            data={"ids": ["1", "2"], "use_filter": "1"},
        )
        self.assertNotIn("ОЗУ, ГБ: 16", self.text(r))
        self.assertIn("Потоков CPU: 4", self.text(r))


if __name__ == "__main__":
    unittest.main(verbosity=2)
