from typing import Any

# ✍️ 第5回 穴①: この下の行の、さらに下に import を1行（django.utils の timezone）
from django.db import models


class ShortURL(models.Model):
    """長い URL と、それに付けた短縮コードの組を1行で持つ表。"""

    url = models.CharField(max_length=2048)  # 元の長い URL（要件: 2048文字まで）
    short_code = models.CharField(max_length=6, unique=True)  # 6文字のコード。同じものは2つ作れない
    created_at = models.DateTimeField()  # 作った日時（save で入れる）
    updated_at = models.DateTimeField()  # 最後に変えた日時（save で入れる）

    def __str__(self) -> str:
        return f"{self.short_code} -> {self.url}"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """保存のたびに、今の時刻を「秒まで」で入れる。作るときは、作った日時にも同じ時刻を入れる。"""
        # ✍️ 第5回 穴①: ここを書く（1行）
        # ✍️ 第5回 穴②: ここを書く（3行）
        super().save(*args, **kwargs)
