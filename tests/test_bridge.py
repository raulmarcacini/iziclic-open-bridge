import copy
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import sqlite3
import bridge


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / "state.sqlite"
        self.task = {"version": 1, "id": "demo-001", "kind": "sum_squares", "payload": {"n": 1000}}

    def approve(self):
        bridge.init(self.db)
        bridge.approve(self.db, self.task, bridge.digest(self.task))

    def changed(self, **updates):
        return {**copy.deepcopy(self.task), **updates}

    def test_preview_no_writes(self):
        with patch("bridge.execute") as fn:
            result = bridge.preview(self.task)
            fn.assert_not_called()
        self.assertFalse(result["executed"])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_canonical_order(self):
        self.assertEqual(bridge.digest(self.task), bridge.digest(dict(reversed(list(self.task.items())))))

    def test_no_implicit_db_creation(self):
        with self.assertRaises(bridge.BridgeError):
            bridge.run(self.db, self.task)
        self.assertFalse(self.db.exists())

    def test_unapproved(self):
        bridge.init(self.db)
        with patch("bridge.execute") as fn:
            with self.assertRaises(bridge.BridgeError):
                bridge.run(self.db, self.task)
            fn.assert_not_called()

    def test_wrong_digest(self):
        bridge.init(self.db)
        with self.assertRaises(bridge.BridgeError):
            bridge.approve(self.db, self.task, "0" * 64)

    def test_mutated_payload(self):
        self.approve()
        with self.assertRaises(bridge.BridgeError):
            bridge.run(self.db, self.changed(payload={"n": 10}))

    def test_id_collision(self):
        self.approve()
        other = self.changed(payload={"n": 10})
        with self.assertRaises(bridge.BridgeError):
            bridge.approve(self.db, other, bridge.digest(other))

    def test_duplicate_approval(self):
        self.approve()
        bridge.run(self.db, self.task)
        self.assertEqual(bridge.approve(self.db, self.task, bridge.digest(self.task))["state"], "completed")

    def test_valid_receipt(self):
        self.approve()
        result = bridge.run(self.db, self.task)
        self.assertEqual(result["receipt"]["result"]["sum_squares"], 332833500)
        self.assertTrue(bridge.verify_receipt(self.task, result["receipt"]))

    def test_replay_no_execution(self):
        self.approve()
        first = bridge.run(self.db, self.task)
        with patch("bridge.execute") as fn:
            second = bridge.run(self.db, self.task)
            fn.assert_not_called()
        self.assertTrue(second["replayed"])
        self.assertEqual(first["receipt"], second["receipt"])

    def test_concurrent_single_execution(self):
        self.approve()
        with patch("bridge.execute", wraps=bridge.execute) as fn:
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: bridge.run(self.db, self.task), range(2)))
            self.assertEqual(fn.call_count, 1)
        self.assertEqual(sorted(r["replayed"] for r in results), [False, True])

    def test_attempt_limit(self):
        self.approve()
        with patch("bridge.execute", side_effect=RuntimeError("synthetic")) as fn:
            for _ in range(3):
                with self.assertRaises(bridge.BridgeError):
                    bridge.run(self.db, self.task)
            self.assertEqual(fn.call_count, 2)
        self.assertEqual(bridge.status(self.db, self.task["id"])["attempts"], 2)

    def test_explicit_retry(self):
        self.approve()
        with patch("bridge.execute", side_effect=RuntimeError("synthetic")):
            with self.assertRaises(bridge.BridgeError):
                bridge.run(self.db, self.task)
        self.assertEqual(bridge.run(self.db, self.task)["receipt"]["attempts"], 2)

    def test_tampered_receipt(self):
        self.approve()
        receipt = bridge.run(self.db, self.task)["receipt"]
        receipt["result"]["sum_squares"] = 0
        self.assertFalse(bridge.verify_receipt(self.task, receipt))
        with bridge.connect(self.db) as conn, bridge.transaction(conn):
            conn.execute("UPDATE jobs SET receipt=?", (json.dumps(receipt),))
        with self.assertRaises(bridge.BridgeError):
            bridge.run(self.db, self.task)

    def test_forged_result_with_recomputed_hashes(self):
        fake = bridge.make_receipt(self.task, {"sum_squares": 0}, 1)
        self.assertFalse(bridge.verify_receipt(self.task, fake))

    def test_unregistered_type(self):
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(self.changed(kind="shell"))

    def test_path_traversal_id(self):
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(self.changed(id="../escape"))

    def test_unknown_field(self):
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(self.changed(command="synthetic"))

    def test_invalid_numbers(self):
        for n in (-1, 100001, True, 1.0, "1"):
            with self.subTest(n=n), self.assertRaises(bridge.BridgeError):
                bridge.validate(self.changed(payload={"n": n}))

    def test_invalid_version(self):
        for v in (True, 2, "1"):
            with self.subTest(v=v), self.assertRaises(bridge.BridgeError):
                bridge.validate(self.changed(version=v))

    def test_duplicate_json_keys(self):
        file = self.root / "task.json"
        file.write_text('{"version":1,"version":1}', encoding="utf-8")
        with self.assertRaises(bridge.BridgeError):
            bridge.load_task(file)

    def test_oversize_json(self):
        file = self.root / "task.json"
        file.write_bytes(b" " * (bridge.MAX_BYTES + 1))
        with self.assertRaises(bridge.BridgeError):
            bridge.load_task(file)

    def test_nonfinite_json(self):
        file = self.root / "task.json"
        file.write_text('{"n":NaN}', encoding="utf-8")
        with self.assertRaises(bridge.BridgeError):
            bridge.load_task(file)

    def test_zero_and_upper_bound(self):
        for n in (0, 100000):
            task = self.changed(payload={"n": n})
            self.assertTrue(bridge.verify_receipt(task, bridge.make_receipt(task, bridge.execute(task), 1)))


if __name__ == "__main__":
    unittest.main()
