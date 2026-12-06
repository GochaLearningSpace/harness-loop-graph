from discount import apply_discount


def test_gold():
    assert apply_discount(1000, "gold") == 900


def test_silver():
    assert apply_discount(1000, "silver") == 950


def test_none():
    assert apply_discount(1000, "none") == 1000


def test_gold_fraction():
    assert apply_discount(999, "gold") == 899
