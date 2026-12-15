"""Independent local proof of concept. No network or arbitrary code execution."""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path

VERSION = "0.2.0-dev"
MAX_BYTES = 16384
MAX_ATTEMPTS = 2
ID = re.compile(r"[a-z][a-z0-9-]{2,63}", re.ASCII)
HEX = re.compile(r"[0-9a-f]{64}", re.ASCII)


class BridgeError(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise BridgeError("Duplicate JSON key")
        obj[key] = value
    return obj


def load_task(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise BridgeError("Task exceeds size limit")
    try:
        task = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(
                              BridgeError("Non-finite JSON value")))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise BridgeError("Invalid JSON task") from exc
    return validate(task)


def validate(task):
    if type(task) is not dict or set(task) != {"version", "id", "kind", "payload"}:
        raise BridgeError("Unexpected task schema")
    if type(task["version"]) is not int or task["version"] != 1:
        raise BridgeError("Unsupported version")
    if type(task["id"]) is not str or not ID.fullmatch(task["id"]):
        raise BridgeError("Invalid task ID")
    payload = task["payload"]
    if task["kind"] == "sum_squares":
        if type(payload) is not dict or set(payload) != {"n"}:
            raise BridgeError("Invalid payload")
        n = payload["n"]
        if type(n) is not int or not 0 <= n <= 100000:
            raise BridgeError("n must be an integer from 0 to 100000")
    elif task["kind"] == "sales_summary":
        validate_sales(payload)
    else:
        raise BridgeError("Unregistered task kind")
    return task


def validate_sales(payload):
    if type(payload) is not dict or set(payload) != {"currency", "rows"}:
        raise BridgeError("Invalid sales payload")
    if payload["currency"] not in ("BRL", "USD", "EUR"):
        raise BridgeError("Unsupported currency")
    rows = payload["rows"]
    if type(rows) is not list or not 1 <= len(rows) <= 100:
        raise BridgeError("Sales row count outside limits")
    seen = set()
    for row in rows:
        if type(row) is not dict or set(row) != {"product", "units", "unit_price_minor"}:
            raise BridgeError("Invalid sales row")
        product = row["product"]
        if type(product) is not str or not ID.fullmatch(product):
            raise BridgeError("Invalid product identifier")
        if product in seen:
            raise BridgeError("Duplicate product")
        seen.add(product)
        for field, maximum in (("units", 100000), ("unit_price_minor", 100000000)):
            value = row[field]
            if type(value) is not int or not 0 <= value <= maximum:
                raise BridgeError("Invalid numeric sales field")


def preview(task):
    validate(task)
    return {"task": task, "task_sha256": digest(task), "executed": False,
            "approval_checked": False}


@contextmanager
def connect(path):
    # The state directory is trusted local operator storage, not remote input.
    # A local user able to modify this database can alter approvals or receipts.
    db = sqlite3.connect(str(path), timeout=5, isolation_level=None)
    try:
        yield db
    finally:
        db.close()


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def init(path):
    with connect(path) as db, transaction(db):
        db.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, task_hash TEXT NOT NULL, task TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 2),
            state TEXT NOT NULL CHECK(state IN ('approved','failed','completed')),
            receipt TEXT
        )""")
    return {"initialized": True}


def require_state(path):
    if not Path(path).is_file():
        raise BridgeError("Initialize a local state database first")


def approve(path, task, expected_hash):
    validate(task)
    actual = digest(task)
    if type(expected_hash) is not str or not HEX.fullmatch(expected_hash) or expected_hash != actual:
        raise BridgeError("Approval digest does not match entire task")
    require_state(path)
    with connect(path) as db, transaction(db):
        row = db.execute("SELECT task_hash,task,state FROM jobs WHERE id=?", (task["id"],)).fetchone()
        serialized = canonical(task).decode("ascii")
        if row:
            if row[:2] != (actual, serialized):
                raise BridgeError("ID already bound to another task")
            return {"id": task["id"], "state": row[2], "task_sha256": actual}
        db.execute("INSERT INTO jobs(id,task_hash,task,state) VALUES(?,?,?,'approved')",
                   (task["id"], actual, serialized))
    return {"id": task["id"], "state": "approved", "task_sha256": actual}


def execute(task):
    # Only built-in deterministic computation, no subprocess, I/O or network.
    validate(task)
    if task["kind"] == "sum_squares":
        n = task["payload"]["n"]
        return {"sum_squares": sum(i * i for i in range(n))}
    payload = task["payload"]
    products = sorted(
        ({"product": row["product"], "units": row["units"],
          "revenue_minor": row["units"] * row["unit_price_minor"]}
         for row in payload["rows"]),
        key=lambda row: row["product"])
    total = sum(row["revenue_minor"] for row in products)
    highest = max(row["revenue_minor"] for row in products)
    return {"currency": payload["currency"], "total_units": sum(row["units"] for row in products),
            "total_revenue_minor": total, "products": products,
            "top_products": [row["product"] for row in products if row["revenue_minor"] == highest and highest > 0]}


def expected_result(task):
    # Independent reconstruction; no call to the execution handler.
    if task["kind"] == "sum_squares":
        n = task["payload"]["n"]
        return {"sum_squares": (n - 1) * n * (2 * n - 1) // 6}
    payload = task["payload"]
    by_product = {}
    revenue = units = 0
    top = []
    highest = 0
    for row in payload["rows"]:
        amount = row["unit_price_minor"] * row["units"]
        units += row["units"]
        revenue += amount
        by_product[row["product"]] = {"product": row["product"], "units": row["units"],
                                      "revenue_minor": amount}
        if amount > highest:
            highest, top = amount, [row["product"]]
        elif amount == highest and amount > 0:
            top.append(row["product"])
    return {"currency": payload["currency"], "total_units": units,
            "total_revenue_minor": revenue,
            "products": [by_product[key] for key in sorted(by_product)],
            "top_products": sorted(top)}


def make_receipt(task, result, attempts):
    body = {"version": 1, "id": task["id"], "task_sha256": digest(task),
            "result": result, "result_sha256": digest(result),
            "attempts": attempts, "state": "completed"}
    return {**body, "receipt_sha256": digest(body)}


def verify_receipt(task, receipt):
    validate(task)
    if type(receipt) is not dict:
        return False
    keys = {"version", "id", "task_sha256", "result", "result_sha256",
            "attempts", "state", "receipt_sha256"}
    if set(receipt) != keys or type(receipt["attempts"]) is not int or not 1 <= receipt["attempts"] <= MAX_ATTEMPTS:
        return False
    # Recompute deterministic result without dispatching any adapter.
    expected = expected_result(task)
    try:
        return canonical(receipt) == canonical(make_receipt(task, expected, receipt["attempts"]))
    except (TypeError, ValueError, RecursionError):
        return False


def run(path, task):
    validate(task)
    require_state(path)
    failure = False
    with connect(path) as db, transaction(db):
        row = db.execute("SELECT task_hash,task,attempts,state,receipt FROM jobs WHERE id=?",
                         (task["id"],)).fetchone()
        if not row or row[:2] != (digest(task), canonical(task).decode("ascii")):
            raise BridgeError("Task not locally approved")
        _, _, attempts, state, stored = row
        if state == "completed":
            receipt = json.loads(stored)
            if not verify_receipt(task, receipt):
                raise BridgeError("Stored receipt integrity mismatch")
            return {"replayed": True, "receipt": receipt}
        if attempts >= MAX_ATTEMPTS:
            raise BridgeError("Attempt limit reached; operator review required")
        attempts += 1
        try:
            result = execute(task)
            receipt = make_receipt(task, result, attempts)
            if not verify_receipt(task, receipt):
                raise BridgeError("Unexpected adapter result")
        except Exception:
            # Do not expose exception payloads. Explicit retry only.
            db.execute("UPDATE jobs SET attempts=?,state='failed' WHERE id=?",
                       (attempts, task["id"]))
            failure = True
        else:
            db.execute("UPDATE jobs SET attempts=?,state='completed',receipt=? WHERE id=?",
                       (attempts, canonical(receipt).decode("ascii"), task["id"]))
    if failure:
        raise BridgeError("Execution failed; explicit retry only")
    return {"replayed": False, "receipt": receipt}


def status(path, ident):
    if type(ident) is not str or not ID.fullmatch(ident):
        raise BridgeError("Invalid task ID")
    require_state(path)
    with connect(path) as db:
        row = db.execute("SELECT task_hash,state,attempts FROM jobs WHERE id=?", (ident,)).fetchone()
    if not row:
        raise BridgeError("Unknown task ID")
    return {"id": ident, "task_sha256": row[0], "state": row[1], "attempts": row[2]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preview").add_argument("task")
    sub.add_parser("init").add_argument("db")
    for name in ("approve", "run"):
        cmd = sub.add_parser(name)
        cmd.add_argument("db")
        cmd.add_argument("task")
        if name == "approve":
            cmd.add_argument("--sha256", required=True)
    cmd = sub.add_parser("status")
    cmd.add_argument("db")
    cmd.add_argument("id")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "preview":
            output = preview(load_task(args.task))
        elif args.cmd == "init":
            output = init(args.db)
        elif args.cmd == "approve":
            output = approve(args.db, load_task(args.task), args.sha256)
        elif args.cmd == "run":
            output = run(args.db, load_task(args.task))
        else:
            output = status(args.db, args.id)
        print(json.dumps(output, indent=2, sort_keys=True))
        return 0
    except (BridgeError, OSError, sqlite3.Error, ValueError, TypeError):
        # No arbitrary path or content disclosure in CLI diagnostics.
        print("Operation refused or failed; review input, approval and local state.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
