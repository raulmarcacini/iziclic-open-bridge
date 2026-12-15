import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bridge

ROOT = Path(__file__).resolve().parents[1]


class SalesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "sales.sqlite"
        self.task = bridge.load_task(ROOT / "examples" / "sales-summary.json")

    def changed(self):
        return copy.deepcopy(self.task)

    def approve(self):
        bridge.init(self.db)
        bridge.approve(self.db, self.task, bridge.digest(self.task))

    def test_expected_sales(self):
        self.approve()
        result = bridge.run(self.db, self.task)["receipt"]["result"]
        self.assertEqual(result["total_units"], 250)
        self.assertEqual(result["total_revenue_minor"], 1945000)
        self.assertEqual(result["top_products"], ["product-b"])
        self.assertEqual([r["revenue_minor"] for r in result["products"]], [588000, 712000, 645000])

    def test_sales_unapproved(self):
        bridge.init(self.db)
        with patch("bridge.execute") as execute:
            with self.assertRaises(bridge.BridgeError):
                bridge.run(self.db, self.task)
            execute.assert_not_called()

    def test_sales_mutation_after_approval(self):
        self.approve()
        other = self.changed()
        other["payload"]["rows"][0]["units"] += 1
        with self.assertRaises(bridge.BridgeError):
            bridge.run(self.db, other)

    def test_sales_replay(self):
        self.approve()
        first = bridge.run(self.db, self.task)
        with patch("bridge.execute") as execute:
            again = bridge.run(self.db, self.task)
            execute.assert_not_called()
        self.assertTrue(again["replayed"])
        self.assertEqual(first["receipt"], again["receipt"])

    def test_sales_fake_receipt(self):
        result = bridge.execute(self.task)
        result["total_revenue_minor"] += 1
        forged = bridge.make_receipt(self.task, result, 1)
        self.assertFalse(bridge.verify_receipt(self.task, forged))

    def test_sales_ties(self):
        other = self.changed()
        other["payload"]["rows"] = [
            {"product": "product-b", "units": 2, "unit_price_minor": 100},
            {"product": "product-a", "units": 1, "unit_price_minor": 200}]
        result = bridge.execute(other)
        self.assertEqual(result["top_products"], ["product-a", "product-b"])
        self.assertTrue(bridge.verify_receipt(other, bridge.make_receipt(other, result, 1)))

    def test_sales_zero(self):
        other = self.changed()
        for row in other["payload"]["rows"]:
            row["units"] = 0
        result = bridge.execute(other)
        self.assertEqual(result["total_revenue_minor"], 0)
        self.assertEqual(result["top_products"], [])
        self.assertTrue(bridge.verify_receipt(other, bridge.make_receipt(other, result, 1)))

    def test_sales_duplicate_product(self):
        other = self.changed()
        other["payload"]["rows"].append(other["payload"]["rows"][0])
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(other)

    def test_sales_invalid_values(self):
        for key, values in (("units", [-1, True, 1.5, 100001]),
                            ("unit_price_minor", [-1, True, "100", 100000001])):
            for value in values:
                other = self.changed()
                other["payload"]["rows"][0][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(bridge.BridgeError):
                    bridge.validate(other)

    def test_sales_disallow_customer_fields(self):
        other = self.changed()
        other["payload"]["rows"][0]["customer"] = "synthetic"
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(other)

    def test_sales_invalid_currency(self):
        other = self.changed()
        other["payload"]["currency"] = "BTC"
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(other)

    def test_sales_empty(self):
        other = self.changed()
        other["payload"]["rows"] = []
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(other)

    def test_sales_unsafe_product_identifier(self):
        other = self.changed()
        other["payload"]["rows"][0]["product"] = "../secret"
        with self.assertRaises(bridge.BridgeError):
            bridge.validate(other)


if __name__ == "__main__":
    unittest.main()
