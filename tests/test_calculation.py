from datetime import date
from decimal import Decimal

from app.calculation import floor_rubles


def test_floor_rubles():
    assert floor_rubles(Decimal("37.50")) == Decimal("37")
    assert floor_rubles(Decimal("125.99")) == Decimal("125")
