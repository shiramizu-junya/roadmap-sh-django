from typing import Any

from django.db import models
from django.utils import timezone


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
        now = timezone.now().replace(microsecond=0)  # 時計を読むのは1回だけ。秒の小数は切り捨てる
        if self._state.adding:  # まだ DB に無い（新しく作る）とき
            self.created_at = now
        self.updated_at = now
        super().save(*args, **kwargs)
