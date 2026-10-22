import json
from unittest.mock import patch
import main


def run_sandbox_locally(code):
    """模擬 Code Interpreter：在本機執行傳入的計算程式。"""
    namespace = {"__name__": "__main__"}
    output = []

    # 攔截 print，取得 sandbox 程式輸出的 JSON
    import builtins
    original_print = builtins.print

    def capture_print(*args, **kwargs):
        output.append(" ".join(str(arg) for arg in args))

    namespace["print"] = capture_print
    exec(compile(code, "<mock-sandbox>", "exec"), namespace)

    return {
        "stream": [{
            "result": {
                "isError": False,
                "structuredContent": {"stdout": output[-1]},
            }
        }]
    }


class FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def invoke(self, operation, payload):
        assert operation == "executeCode"
        return run_sandbox_locally(payload["code"])


def call_tool():
    # Strands @tool 可能提供工具包裝；以實際公開的 callable 呼叫
    return main.calculate_loyalty_discount(
        loyalty_points=4250,
        tier="Gold",
        order_total=150.0,
        product_category="standard",
    )


def check_result(data, fallback):
    assert data["order_total"] == 150.0
    assert data["tier_discount_pct"] == 10
    assert "tier_discount" in data
    assert "points_redeemed" in data
    assert "points_discount" in data
    assert "final_total" in data
    assert "total_savings" in data
    assert "points_earned" in data
    assert "remaining_points" in data

    if fallback:
        assert data["final_total"] == 135.0, data
        assert data["points_redeemed"] == 0, data
        assert data["points_discount"] == 0.0, data
        assert data["points_earned"] == 0, data
        assert data["remaining_points"] == 4250, data
        assert data["fallback"] is True
    else:
        assert data["final_total"] == 99.0, data
        assert data["points_redeemed"] == 4000, data
        assert data["tier_discount"] == 11.0, data
        assert data["points_discount"] == 40.0, data
        assert data["points_earned"] == 99, data
        assert data["remaining_points"] == 349, data

    print(json.dumps(data, indent=2))


print("\n=== Test 1: normal sandbox response ===")
with patch.object(main, "code_session", return_value=FakeSession()):
    normal = json.loads(call_tool())
check_result(normal, fallback=False)
print("PASS: normal path")

print("\n=== Test 2: Code Interpreter unavailable ===")
with patch.object(
    main, "code_session",
    side_effect=RuntimeError("Simulated Code Interpreter outage"),
):
    fallback = json.loads(call_tool())
check_result(fallback, fallback=True)
print("PASS: fallback path")

print("\nALL TESTS PASSED")
