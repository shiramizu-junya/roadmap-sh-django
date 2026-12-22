from django.core.management.base import BaseCommand, CommandParser

from shop.models import Order  # noqa: F401  ④で使う。④を書いたら、この noqa の印を消す


# お店の人の代わりに、ターミナルから注文の状態を進める
# 使い方: uv run python manage.py advance_order 3 shipped
class Command(BaseCommand):
    help = "注文の状態を進める（確定 → 発送済み → 完了）"

    def add_arguments(self, parser: CommandParser) -> None:
        # ✍️ realtime 第1回 ④-1: 受け取るもの（どの注文か・どの状態にするか）を決める（2行）
        pass

    def handle(self, *args: object, order_id: int, status: str, **options: object) -> None:
        # ✍️ realtime 第1回 ④-2: 注文を探して状態を進め、「注文 3: 確定 → 発送済み」と出す（4行ほど）
        pass
