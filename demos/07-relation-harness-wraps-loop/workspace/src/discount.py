import math

RATES = {"gold": 0.01, "silver": 0.05}   # 会員ランクごとの割引率


def apply_discount(price: int, rank: str) -> int:
    """割引後の価格（円未満は切り捨て）。"""
    return math.floor(price * (1 - RATES.get(rank, 0)))
