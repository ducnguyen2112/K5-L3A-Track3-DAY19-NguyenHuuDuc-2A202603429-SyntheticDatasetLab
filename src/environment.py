"""Deterministic sales databases and a bounded, read-only SQL action."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import random
import sqlite3
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_DIR = ROOT / "data" / "databases"
SEEDS = (19, 23, 41)
SCHEMA = """CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY, name TEXT NOT NULL, city TEXT NOT NULL
);
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY, name TEXT NOT NULL
);
CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(customer_id),
    order_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('completed','pending','cancelled'))
);
CREATE TABLE order_items (
    item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id),
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    unit_price INTEGER NOT NULL CHECK(unit_price >= 0)
);"""
RULES = """Ngày lưu dạng YYYY-MM-DD; tiền là số nguyên VND.
Doanh thu = SUM(quantity * unit_price), chỉ tính đơn status = 'completed'.
customer_id NULL là khách vãng lai; không gán doanh thu này cho khách đã đăng ký.
Đơn không có dòng hàng có tổng tiền 0. Một sản phẩm có thể lặp ở nhiều dòng của một đơn.
Tên khách có thể trùng: định danh bằng customer_id. Không làm tròn tiền trừ khi đề yêu cầu.
Chỉ đọc 4 bảng trên. Không dùng ngày hiện tại, file, mạng, bảng hệ thống hay extension.
Chỉ trả một truy vấn SQLite, không giải thích. Không được sửa database."""


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, values) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in values), encoding="utf-8")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _save(path: Path, customers, products, orders, items) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Replace only this named generated database; no recursive filesystem operations.
    path.unlink(missing_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO customers VALUES (?,?,?)", customers)
        db.executemany("INSERT INTO products VALUES (?,?)", products)
        db.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
        db.executemany("INSERT INTO order_items VALUES (?,?,?,?,?)", items)
        counts = {table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                  for table in ("customers", "products", "orders", "order_items")}
    return {"path": path.relative_to(ROOT).as_posix(), "rows": counts, "sha256": sha256(path)}


def build_seed(seed: int) -> dict:
    rng = random.Random(seed)
    cities = ["Hà Nội", "Đà Nẵng", "TP.HCM", "Huế"]
    customers = [(i, f"Khách {i % 17:02d}", rng.choice(cities)) for i in range(1, 31)]
    products = [(i, name) for i, name in enumerate(
        ["Bàn phím", "Chuột", "Màn hình", "Tai nghe", "Cáp USB", "Webcam", "Đế laptop", "Loa"], 1)]
    orders, items = [], []
    from datetime import date, timedelta
    for oid in range(1, 101):
        # Customer 30 and product 8 intentionally have no activity.
        customer = None if oid % 19 == 0 else rng.randint(1, 29)
        day = (date(2026, 10, 1) + timedelta(days=rng.randrange(75))).isoformat()
        status = rng.choices(["completed", "pending", "cancelled"], weights=[6, 2, 2])[0]
        orders.append((oid, customer, day, status))
        # An empty completed order must be handled as total 0, not dropped.
        for _ in range(0 if oid % 23 == 0 else rng.randint(1, 4)):
            items.append((len(items) + 1, oid, rng.randint(1, 7), rng.randint(1, 4),
                          rng.choice([0, 50000, 120000, 200000, 350000])))
    return _save(DB_DIR / f"sales_{seed}.sqlite", customers, products, orders, items)


def build_edge() -> dict:
    # Deliberate counterexamples: ties, duplicate names, guests, empty orders,
    # cancelled-only customers, duplicate product lines, month boundaries.
    customers = [(1, "An", "Hà Nội"), (2, "An", "Hà Nội"), (3, "Bình", "Đà Nẵng"),
                 (4, "Chi", "Huế"), (5, "Dũng", "TP.HCM"), (6, "Em", "Huế")]
    products = [(1, "Bàn phím"), (2, "Chuột"), (3, "Cáp USB"), (4, "Chưa bán")]
    orders = [(1, 1, "2026-10-31", "completed"), (2, 1, "2026-11-01", "completed"),
              (3, 2, "2026-11-30", "completed"), (4, 2, "2026-12-01", "cancelled"),
              (5, 3, "2026-11-15", "cancelled"), (6, None, "2026-11-16", "completed"),
              (7, 5, "2026-11-20", "completed"), (8, 5, "2026-11-20", "pending"),
              (9, 6, "2026-11-21", "completed"), (10, 6, "2026-11-21", "completed")]
    items = [(1, 1, 1, 1, 100000), (2, 2, 2, 1, 50000), (3, 2, 2, 1, 50000),
             (4, 3, 1, 1, 100000), (5, 3, 2, 2, 50000), (6, 4, 1, 100, 100000),
             (7, 5, 3, 1, 30000), (8, 6, 1, 1, 900000), (9, 8, 1, 1, 999999),
             (10, 9, 3, 1, 0), (11, 10, 3, 1, 0)]
    return _save(DB_DIR / "sales_edge.sqlite", customers, products, orders, items)


def build_databases() -> list[dict]:
    databases = [build_seed(seed) for seed in SEEDS] + [build_edge()]
    write_json(ROOT / "data" / "database_manifest.json", {"seeds": list(SEEDS), "databases": databases})
    return databases


def database_paths() -> list[Path]:
    return [DB_DIR / f"sales_{seed}.sqlite" for seed in SEEDS] + [DB_DIR / "sales_edge.sqlite"]


class QueryRejected(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code


ALLOWED_TABLES = {"customers", "products", "orders", "order_items"}
ALLOWED_FUNCTIONS = {"count", "sum", "avg", "min", "max", "total", "round", "coalesce", "ifnull",
                     "nullif", "date", "strftime", "julianday", "lower", "upper", "length", "substr",
                     "substring", "trim", "abs", "row_number", "rank", "dense_rank", "lag", "lead"}


def run_readonly(path: Path, sql: str, *, max_steps: int = 200000, timeout: float = 0.5,
                 max_rows: int = 2000) -> dict:
    if not isinstance(sql, str) or not sql.strip():
        raise QueryRejected("empty_sql", "SQL rỗng hoặc không phải chuỗi")
    if len(sql) > 12000:
        raise QueryRejected("sql_too_long", "SQL vượt 12000 ký tự")
    if not path.is_file():
        raise FileNotFoundError(path)
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    blocked = []
    steps = 0
    started = time.monotonic()

    def authorizer(action, arg1, arg2, database, trigger):
        allowed = action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE)
        if action == sqlite3.SQLITE_READ:
            allowed = arg1 in ALLOWED_TABLES and database in ("main", None)
        elif action == sqlite3.SQLITE_FUNCTION:
            allowed = (arg2 or "").lower() in ALLOWED_FUNCTIONS
        if not allowed:
            blocked.append(f"operation={action}, object={arg1 or arg2}")
        return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY

    def progress():
        nonlocal steps
        steps += 1000
        return int(steps >= max_steps or time.monotonic() - started > timeout)

    try:
        db.execute("PRAGMA query_only = ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1000000)
        db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 48000)
        db.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 20)
        db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 100)
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        db.set_authorizer(authorizer)
        db.set_progress_handler(progress, 1000)
        cursor = db.execute(sql)
        if not cursor.description:
            raise QueryRejected("not_a_query", "Không trả bảng kết quả")
        rows = cursor.fetchmany(max_rows + 1)
        if len(rows) > max_rows:
            raise QueryRejected("row_limit", f"Vượt {max_rows} dòng")
        return {"columns": len(cursor.description), "rows": [list(row) for row in rows]}
    except sqlite3.Error as exc:
        if blocked:
            raise QueryRejected("forbidden_operation", blocked[0]) from exc
        if "interrupted" in str(exc).lower():
            raise QueryRejected("execution_limit", "Vượt giới hạn bước hoặc thời gian") from exc
        raise QueryRejected("sql_error", str(exc)) from exc
    finally:
        db.close()


class SalesEnvironment:
    """One SQL submission is one action and one terminal trajectory step."""

    def __init__(self, task: dict):
        self.task = task
        self.done = True

    def reset(self, seed: int = 19) -> dict:
        if seed not in SEEDS:
            raise ValueError(f"seed must be one of {SEEDS}")
        self.done = False
        self.seed = seed
        return {"task_id": self.task["task_id"], "question": self.task["question"],
                "schema": SCHEMA, "rules": RULES, "seed": seed, "actions": ["submit_sql"]}

    def step(self, sql: str) -> dict:
        if self.done:
            raise RuntimeError("Call reset before another action")
        from .verifier import verify
        result = verify(self.task, sql)
        self.done = True
        return {"done": True, "reward": int(result["passed"]), "verification": result}
