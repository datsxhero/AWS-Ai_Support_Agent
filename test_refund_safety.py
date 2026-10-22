import unittest


def validate_refund_request(order_id, reason):
    if not order_id or not str(order_id).strip():
        return False
    if not reason or not str(reason).strip():
        return False
    return True


class TestRefundSafety(unittest.TestCase):
    def test_missing_order_id(self):
        self.assertFalse(validate_refund_request("", "Damaged item"))

    def test_missing_reason(self):
        self.assertFalse(validate_refund_request("ORD-001", ""))

    def test_complete_request(self):
        self.assertTrue(validate_refund_request("ORD-001", "Damaged item"))


if __name__ == "__main__":
    unittest.main()
