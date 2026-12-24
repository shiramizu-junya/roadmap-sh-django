from django.core.management.base import BaseCommand, CommandError, CommandParser

from shop.models import Order


# お店の人の代わりに、ターミナルから注文の状態を進める
# 使い方: uv run python manage.py advance_order 3 shipped
class Command(BaseCommand):
    help = "注文の状態を進める（確定 → 発送済み → 完了）"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("order_id", type=int)
        parser.add_argument("status", choices=Order.Status.values)

    def handle(self, *args: object, order_id: int, status: str, **options: object) -> None:
        try:
            order = Order.objects.get(id=order_id)
            before = order.get_status_display()
            order.change_status(status)  # 進んでよいかは、モデルが決める
        except Order.DoesNotExist as e:
            raise CommandError(f"注文 {order_id} はありません") from e
        except ValueError as e:
            raise CommandError(str(e)) from e
        self.stdout.write(f"注文 {order_id}: {before} → {order.get_status_display()}")
        self.stdout.write(f"持ち主: {order.user.username}")
