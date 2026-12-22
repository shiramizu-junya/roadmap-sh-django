from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from accounts.models import User
from shop.models import Order


@pytest.fixture
def order(user: User) -> Order:
    return Order.objects.create(user=user, total=Decimal("2980"))


# ---- realtime 第1回: お店の代わりに、ターミナルから状態を進める ----------------


def test_advance_order_ships_order(order: Order) -> None:
    out = StringIO()
    call_command("advance_order", order.id, "shipped", stdout=out)

    assert Order.objects.get(id=order.id).status == "shipped"
    assert f"注文 {order.id}: 確定 → 発送済み" in out.getvalue()


def test_advance_order_unknown_order(db) -> None:
    with pytest.raises(CommandError, match="注文 999 はありません"):
        call_command("advance_order", 999, "shipped")


def test_advance_order_cannot_skip_shipping(order: Order) -> None:
    with pytest.raises(CommandError, match="「確定」から「完了」には進めません"):
        call_command("advance_order", order.id, "completed")

    assert Order.objects.get(id=order.id).status == "placed"  # 台帳は変わっていない
