import unittest
from discount_logic import calculate_discount

class TestDiscountLogic(unittest.TestCase):
    def test_standard_order(self):
        r = calculate_discount(4250, "Gold", 150)
        self.assertEqual(r["points_redeemed"], 4000)
        self.assertEqual(r["final_total"], 99.0)
        self.assertEqual(r["remaining_points"], 349)

    def test_zero_points(self):
        self.assertEqual(calculate_discount(0, "Silver", 100)["final_total"], 100.0)

    def test_zero_order(self):
        self.assertEqual(calculate_discount(1000, "Gold", 0)["final_total"], 0.0)

    def test_platinum_order(self):
        r = calculate_discount(1000, "Platinum", 100)
        self.assertEqual(r["points_redeemed"], 1000)
        self.assertEqual(r["final_total"], 76.5)

if __name__ == "__main__":
    unittest.main()
