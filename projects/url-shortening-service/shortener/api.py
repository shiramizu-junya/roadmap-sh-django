import secrets  # noqa: F401 -- 穴③ で使う
import string
from datetime import datetime

from ninja import NinjaAPI, Schema, Status  # noqa: F401 -- Status は穴② で使う
from pydantic import ConfigDict
from pydantic.alias_generators import to_camel

from .models import ShortURL  # noqa: F401 -- 穴② で使う

api = NinjaAPI(title="URL Shortening Service")

# 短縮コードに使う62種類の文字（A-Z・a-z・0-9）
CODE_CHARS = string.ascii_letters + string.digits


class ShortenIn(Schema):
    """画面から届く本文の形: {"url": "..."}"""

    url: str


class ShortURLOut(Schema):
    """画面へ返す本文の形。項目名は camelCase（short_code → shortCode）にして返す。"""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int
    url: str
    short_code: str
    created_at: datetime
    updated_at: datetime


def make_code() -> str:
    """62種類の文字から、ランダムに6文字を選んでつなげる。"""
    # ✍️ 第1回 穴③: ここを書く（1行）。下の raise の行は、書き終えたら消す
    return "".join(secrets.choice(CODE_CHARS) for _ in range(6))


@api.post("/shorten", response={201: ShortURLOut}, by_alias=True)
def shorten(request, payload: ShortenIn):
    # ✍️ 第1回 穴②: ここを書く（2行）。下の raise の行は、書き終えたら消す
    short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
    return Status(201, short_url)
