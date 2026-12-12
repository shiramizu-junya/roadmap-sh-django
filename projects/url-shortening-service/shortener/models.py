from django.db import models


class ShortURL(models.Model):
    """長い URL と、それに付けた短縮コードの組を1行で持つ表。"""

    url = models.CharField(max_length=2048)  # 元の長い URL（要件: 2048文字まで）
    short_code = models.CharField(max_length=6, unique=True)  # 6文字のコード。同じものは2つ作れない
    created_at = models.DateTimeField(auto_now_add=True)  # 作った日時（最初の保存で1回だけ入る）
    updated_at = models.DateTimeField(auto_now=True)  # 最後に変えた日時（保存のたびに入る）

    def __str__(self) -> str:
        return f"{self.short_code} -> {self.url}"
