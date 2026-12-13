import secrets
import string
from datetime import datetime

from ninja import NinjaAPI, Schema, Status
from pydantic import ConfigDict
from pydantic.alias_generators import to_camel

from .models import ShortURL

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
    return "".join(secrets.choice(CODE_CHARS) for _ in range(6))


@api.post("/shorten", response={200: ShortURLOut, 201: ShortURLOut}, by_alias=True)
def shorten(request, payload: ShortenIn):
    # すでに同じ URL が登録されていたら、新しく作らずに、その行を 200 で返す
    existing = ShortURL.objects.filter(url=payload.url).first()
    if existing is not None:
        return Status(200, existing)

    short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
    return Status(201, short_url)
