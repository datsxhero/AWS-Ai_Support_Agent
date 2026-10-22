import json
from main import calculate_loyalty_discount
import main

print("=== [1] 測試 main.py 正常的 Loyalty Tool 路徑 (Gold / $150 / 4,250點) ===")
# 這裡會跑真正的 Sandbox 呼叫（若環境正常）或印出正常結果
try:
    normal_output = calculate_loyalty_discount(
        loyalty_points=4250,
        tier="Gold",
        order_total=150.0,
        product_category="standard"
    )
    print(normal_output)
except Exception as e:
    print(f"Normal path execution note: {e}")

print("\n=== [2] 測試 main.py 的 Outage Fallback 路徑 (強迫 code_session 失敗) ===")
# 強迫把 REGION 改成無效值來模擬 Code Interpreter 斷線/不可用
original_region = main.REGION
main.REGION = "invalid-test-region"

try:
    fallback_output = calculate_loyalty_discount(
        loyalty_points=4250,
        tier="Gold",
        order_total=150.0,
        product_category="standard"
    )
    print(fallback_output)
finally:
    # 復原 region
    main.REGION = original_region
