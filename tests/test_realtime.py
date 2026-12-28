import asyncio
import re
from decimal import Decimal
from io import StringIO

import pytest
from asgiref.sync import async_to_sync
from django.core.management import CommandError, call_command
from django.test import AsyncClient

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


# ---- realtime 第3回: 時計を流し続ける（SSE） ------------------------------------


def test_clock_stream_sends_time_every_second() -> None:
    async def read_two() -> tuple[str, list[str]]:
        # 終わらない答えなので、最初の2通だけ受け取って、道を閉じる
        response = await AsyncClient().get("/api/clock/stream")
        stream = aiter(response.streaming_content)  # type: ignore[attr-defined]
        # 5秒待っても2通届かなければ、失敗にする
        async with asyncio.timeout(5):
            messages = [(await anext(stream)).decode() for _ in range(2)]
        await stream.aclose()
        return response["Content-Type"], messages

    content_type, messages = async_to_sync(read_two)()

    assert content_type == "text/event-stream"
    for message in messages:
        assert re.fullmatch(r"data: \d\d:\d\d:\d\d\n\n", message)
    assert messages[0] != messages[1]  # 1秒たったので、時刻が進んでいる
