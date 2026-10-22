import math

EARN_RATES = {"standard": 1, "device": 2, "fresh": 5}
TIER_RATES = {"Silver": 0.00, "Gold": 0.10, "Platinum": 0.15}


def calculate_discount(loyalty_points, tier, order_total, product_category="standard"):
    if order_total < 0 or loyalty_points < 0:
        raise ValueError("Order total and loyalty points must be non-negative.")
    if tier not in TIER_RATES:
        raise ValueError("Invalid membership tier.")
    if product_category not in EARN_RATES:
        raise ValueError("Invalid product category.")

    points_redeemed = min(
        (loyalty_points // 500) * 500,
        int((order_total * 0.5) // 5) * 500,
    )
    points_discount = points_redeemed / 100
    subtotal = order_total - points_discount
    tier_discount = subtotal * TIER_RATES[tier]
    final_total = subtotal - tier_discount
    points_earned = math.floor(final_total * EARN_RATES[product_category])

    return {
        "order_total": round(order_total, 2),
        "points_redeemed": points_redeemed,
        "points_discount": round(points_discount, 2),
        "tier_discount": round(tier_discount, 2),
        "final_total": round(final_total, 2),
        "total_savings": round(order_total - final_total, 2),
        "points_earned": points_earned,
        "remaining_points": loyalty_points - points_redeemed + points_earned,
    }
