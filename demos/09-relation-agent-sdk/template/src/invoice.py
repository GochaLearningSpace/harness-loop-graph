import math

MEMBER_RATE = 0.01   # 会員割引率
TAX_RATE = 0.10      # 消費税率


def calc_total(items, member):
    """請求金額（税込・円）を返す。

    items: [(単価, 数量), ...]
    member: 会員なら True（小計から割引）
    消費税は割引後の金額にかけ、円未満は切り捨てる。
    """
    subtotal = sum(price * qty for price, qty in items)
    if member:
        subtotal = subtotal * (1 - MEMBER_RATE)
    return math.floor(subtotal * (1 + TAX_RATE))
