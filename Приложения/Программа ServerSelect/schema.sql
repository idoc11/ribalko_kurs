-- Схема базы данных ИС «Выбор конфигурации сервера для БИС»
-- СУБД: SQLite 3

CREATE TABLE users (
    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
    login VARCHAR(30)  NOT NULL UNIQUE,
    password_hash VARCHAR(200) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role VARCHAR(10)  NOT NULL
        CHECK (role IN ('admin', 'engineer'))
);

CREATE TABLE servers (
    id_server INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL UNIQUE,
    vendor VARCHAR(60)  NOT NULL,
    form_factor VARCHAR(20)  NOT NULL,
    cpu_model VARCHAR(60)  NOT NULL,
    cores INTEGER NOT NULL
        CHECK (cores BETWEEN 1 AND 256),
    threads INTEGER NOT NULL
        CHECK (threads >= cores),
    freq_ghz REAL NOT NULL
        CHECK (freq_ghz > 0),
    ram_gb INTEGER NOT NULL
        CHECK (ram_gb > 0),
    ram_max_gb INTEGER NOT NULL
        CHECK (ram_max_gb >= ram_gb),
    ssd_count INTEGER NOT NULL DEFAULT 0
        CHECK (ssd_count >= 0),
    ssd_tb REAL NOT NULL DEFAULT 0
        CHECK (ssd_tb >= 0),
    ssd_raid VARCHAR(4) NOT NULL DEFAULT 'none',
    hdd_count INTEGER NOT NULL DEFAULT 0
        CHECK (hdd_count >= 0),
    hdd_tb REAL NOT NULL DEFAULT 0
        CHECK (hdd_tb >= 0),
    hdd_raid VARCHAR(4) NOT NULL DEFAULT 'none',
    bays INTEGER NOT NULL
        CHECK (bays >= 0),
    net_ports INTEGER NOT NULL
        CHECK (net_ports >= 0),
    net_speed_gbps INTEGER NOT NULL
        CHECK (net_speed_gbps > 0),
    psu_redundant INTEGER NOT NULL DEFAULT 0
        CHECK (psu_redundant IN (0, 1)),
    hot_swap INTEGER NOT NULL DEFAULT 0
        CHECK (hot_swap IN (0, 1)),
    bmc INTEGER NOT NULL DEFAULT 0
        CHECK (bmc IN (0, 1)),
    ecc INTEGER NOT NULL DEFAULT 1
        CHECK (ecc IN (0, 1)),
    warranty_years INTEGER NOT NULL DEFAULT 1
        CHECK (warranty_years >= 0),
    power_w INTEGER NOT NULL
        CHECK (power_w > 0),
    price_trub REAL NOT NULL
        CHECK (price_trub > 0),
    pros TEXT,
    cons TEXT,
    in_compare INTEGER NOT NULL DEFAULT 0
        CHECK (in_compare IN (0, 1)),
    id_user INTEGER
        REFERENCES users(id_user),
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE criteria (
    id_criterion INTEGER PRIMARY KEY AUTOINCREMENT,
    code VARCHAR(5)   NOT NULL UNIQUE,
    name VARCHAR(60)  NOT NULL,
    field VARCHAR(30)  NOT NULL,
    unit VARCHAR(20)  NOT NULL,
    direction VARCHAR(3)   NOT NULL
        CHECK (direction IN ('max', 'min')),
    rank INTEGER NOT NULL
        CHECK (rank >= 1),
    weight REAL NOT NULL
        CHECK (weight >= 0),
    target REAL,
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1))
);

CREATE TABLE requirements (
    id_requirement INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(60) NOT NULL,
    field VARCHAR(30) NOT NULL,
    op VARCHAR(2) NOT NULL
        CHECK (op IN ('>=', '<=', '=')),
    value REAL NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1))
);

CREATE TABLE calculations (
    id_calculation INTEGER PRIMARY KEY AUTOINCREMENT,
    id_user INTEGER NOT NULL
        REFERENCES users(id_user),
    created_at DATETIME NOT NULL
        DEFAULT (datetime('now', 'localtime')),
    title VARCHAR(120) NOT NULL,
    use_filter INTEGER NOT NULL DEFAULT 1,
    weights_json TEXT NOT NULL,
    id_server INTEGER
        REFERENCES servers(id_server) ON DELETE SET NULL
);

CREATE TABLE calc_items (
    id_calc_item INTEGER PRIMARY KEY AUTOINCREMENT,
    id_calculation INTEGER NOT NULL
        REFERENCES calculations(id_calculation) ON DELETE CASCADE,
    id_server INTEGER
        REFERENCES servers(id_server) ON DELETE SET NULL,
    server_name VARCHAR(100) NOT NULL,
    score REAL,
    place INTEGER,
    passed INTEGER NOT NULL,
    reasons TEXT
);
